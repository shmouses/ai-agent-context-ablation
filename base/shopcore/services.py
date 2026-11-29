from __future__ import annotations

from shopcore import clock, events, inventory, pricing
from shopcore.errors import InvalidTransition, ValidationError
from shopcore.events import EventBus
from shopcore.models import LineItem, Order, OrderStatus
from shopcore.repo import Repo


def place_order(repo: Repo, bus: EventBus, customer_id: str, lines: list[tuple[str, int]]) -> Order:
    if not lines:
        raise ValidationError("order has no lines", code="empty_order")
    customer = repo.customer(customer_id)
    items = []
    for sku, qty in lines:
        product = repo.product(sku)
        items.append(LineItem(sku=sku, qty=qty, unit_price=product.price, taxable=product.taxable))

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
    order = repo.order(order_id)
    if order.status is not OrderStatus.PLACED:
        raise InvalidTransition(f"cannot ship order in status {order.status.value}")
    _transition(order, OrderStatus.SHIPPED)
    repo.save_order(order)
    bus.publish(events.ORDER_SHIPPED, order_id=order.id)
    return order


def get_order(repo: Repo, order_id: str) -> Order:
    return repo.order(order_id)


def _transition(order: Order, status: OrderStatus) -> None:
    order.status = status
    order.history.append((clock.now(), status))
