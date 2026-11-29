"""HTTP-style handlers.

Handlers are the boundary: they validate the raw payload, call one service
function, and turn the result or a DomainError into a response dict of the form
`{"status": int, "body": dict}`. Handlers never touch `ctx.repo` directly.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from shopcore import services
from shopcore.errors import DomainError, InsufficientStock, InvalidTransition, NotFound, ValidationError
from shopcore.events import EventBus
from shopcore.models import Order
from shopcore.repo import Repo

Response = dict[str, Any]

# Maps domain error types to HTTP status codes. First match wins; anything
# else becomes a 400. Add new error types here.
_STATUS_FOR: list[tuple[type[DomainError], int]] = [
    (NotFound, 404),
    (ValidationError, 400),
    (InsufficientStock, 409),
    (InvalidTransition, 409),
]


@dataclass
class AppContext:
    """Dependencies handed to every handler."""

    repo: Repo
    bus: EventBus


def handle_place_order(ctx: AppContext, payload: dict[str, Any]) -> Response:
    """POST /orders. Payload: {"customer_id": str, "lines": [{"sku": str, "qty": int}]}. Returns 201."""
    try:
        customer_id = _require_str(payload, "customer_id")
        lines = _parse_lines(payload.get("lines"))
        order = services.place_order(ctx.repo, ctx.bus, customer_id, lines)
    except DomainError as err:
        return _error(err)
    return {"status": 201, "body": _order_body(order)}


def handle_get_order(ctx: AppContext, payload: dict[str, Any]) -> Response:
    """GET /orders/{order_id}. Returns 200 or 404."""
    try:
        order = services.get_order(ctx.repo, _require_str(payload, "order_id"))
    except DomainError as err:
        return _error(err)
    return {"status": 200, "body": _order_body(order)}


def handle_cancel_order(ctx: AppContext, payload: dict[str, Any]) -> Response:
    """POST /orders/{order_id}/cancel. Returns 200, 404 or 409."""
    try:
        order = services.cancel_order(ctx.repo, ctx.bus, _require_str(payload, "order_id"))
    except DomainError as err:
        return _error(err)
    return {"status": 200, "body": _order_body(order)}


def handle_ship_order(ctx: AppContext, payload: dict[str, Any]) -> Response:
    """POST /orders/{order_id}/ship. Returns 200, 404 or 409."""
    try:
        order = services.ship_order(ctx.repo, ctx.bus, _require_str(payload, "order_id"))
    except DomainError as err:
        return _error(err)
    return {"status": 200, "body": _order_body(order)}


def _require_str(payload: dict[str, Any], key: str) -> str:
    """Return a non-empty string field or raise ValidationError(code="missing_<key>")."""
    value = payload.get(key)
    if not isinstance(value, str) or not value:
        raise ValidationError(f"{key} is required", code=f"missing_{key}")
    return value


def _parse_lines(raw: Any) -> list[tuple[str, int]]:
    """Validate the "lines" field into (sku, qty) tuples. Rejects bools as qty."""
    if not isinstance(raw, list):
        raise ValidationError("lines must be a list", code="invalid_lines")
    lines = []
    for entry in raw:
        if not isinstance(entry, dict):
            raise ValidationError("each line must be an object", code="invalid_lines")
        sku, qty = entry.get("sku"), entry.get("qty")
        # bool is a subclass of int in Python, so exclude it explicitly.
        if not isinstance(sku, str) or not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            raise ValidationError("line needs sku and positive integer qty", code="invalid_lines")
        lines.append((sku, qty))
    return lines


def _order_body(order: Order) -> dict[str, Any]:
    """Serialize an order. All amounts are integer cents."""
    t = order.totals
    return {
        "id": order.id,
        "customer_id": order.customer_id,
        "status": order.status.value,
        "subtotal_cents": t.subtotal.cents,
        "discount_cents": t.discount.cents,
        "tax_cents": t.tax.cents,
        "total_cents": t.total.cents,
        "lines": [{"sku": i.sku, "qty": i.qty, "unit_price_cents": i.unit_price.cents} for i in order.items],
    }


def _error(err: DomainError) -> Response:
    """Convert a DomainError into an error response using _STATUS_FOR."""
    status = next((code for kind, code in _STATUS_FOR if isinstance(err, kind)), 400)
    return {"status": status, "body": {"error": err.code, "message": str(err)}}
