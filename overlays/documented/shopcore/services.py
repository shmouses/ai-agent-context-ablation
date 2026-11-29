"""Use cases.

Each public function here is one business operation. Services load entities
from the `Repo`, call pricing and inventory, persist the result, and publish an
event. API handlers call exactly one service function; they never reach into
the repo themselves.
"""
from __future__ import annotations

from shopcore import clock, events, inventory, pricing
from shopcore.errors import InvalidTransition, ValidationError
from shopcore.events import EventBus
from shopcore.models import LineItem, Order, OrderStatus
from shopcore.repo import Repo


def place_order(repo: Repo, bus: EventBus, customer_id: str, lines: list[tuple[str, int]]) -> Order:
    """Create an order for `customer_id` from `(sku, qty)` lines.

    Steps: validate lines, snapshot product prices into LineItems, reserve stock
    (all-or-nothing), price the order, save it and publish `order.placed`.

    Raises NotFound for an unknown customer or sku, ValidationError for an empty
    order, InsufficientStock when any line cannot be reserved.
    """
    if not lines:
        raise ValidationError("order has no lines", code="empty_order")
    customer = repo.customer(customer_id)
    items = []
    for sku, qty in lines:
        product = repo.product(sku)
        # Prices are copied onto the line so later price changes do not alter the order.
        items.append(LineItem(sku=sku, qty=qty, unit_price=product.price, taxable=product.taxable))

    # Reserve every line; on any failure, release what was already reserved.
    reserved: list[tuple[str, int]] = []
    try:
        for item in items:
            inventory.reserve(repo, bus, item.sku, item.qty)
            reserved.append((item.sku, item.qty))
    except Exception:
        for sku, qty in reserved:
            inventory.release(repo, sku, qty)
        raise

    totals = pricing.compute_totals(customer.tier, customer.region, items)
    # Timestamps always come from the shop clock so tests can freeze time.
    created = clock.now()
    order = Order(
        id=repo.next_order_id(),
        customer_id=customer.id,
        items=items,
        totals=totals,
        created_at=created,
        history=[(created, OrderStatus.PLACED)],
    )
    repo.save_order(order)
    bus.publish(events.ORDER_PLACED, order_id=order.id, customer_id=customer.id, total_cents=totals.total.cents)
    return order


def cancel_order(repo: Repo, bus: EventBus, order_id: str) -> Order:
    """Cancel a placed order, return its stock, and publish `order.cancelled`.

    Raises InvalidTransition unless the order is still `placed`.
    """
    order = repo.order(order_id)
    if order.status is not OrderStatus.PLACED:
        raise InvalidTransition(f"cannot cancel order in status {order.status.value}")
    for item in order.items:
        inventory.release(repo, item.sku, item.qty)
    _transition(order, OrderStatus.CANCELLED)
    repo.save_order(order)
    bus.publish(events.ORDER_CANCELLED, order_id=order.id)
    return order


def ship_order(repo: Repo, bus: EventBus, order_id: str) -> Order:
    """Mark a placed order as shipped and publish `order.shipped`."""
    order = repo.order(order_id)
    if order.status is not OrderStatus.PLACED:
        raise InvalidTransition(f"cannot ship order in status {order.status.value}")
    _transition(order, OrderStatus.SHIPPED)
    repo.save_order(order)
    bus.publish(events.ORDER_SHIPPED, order_id=order.id)
    return order


def get_order(repo: Repo, order_id: str) -> Order:
    """Return an order by id. Raises NotFound."""
    return repo.order(order_id)


def _transition(order: Order, status: OrderStatus) -> None:
    """Change an order's status and append the change to its history.

    This is the only place that writes `order.status`.
    """
    order.status = status
    order.history.append((clock.now(), status))
