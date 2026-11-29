from __future__ import annotations

from shopcore import events
from shopcore.errors import InsufficientStock, ValidationError
from shopcore.events import EventBus
from shopcore.repo import Repo

LOW_STOCK_THRESHOLD = 3


def reserve(repo: Repo, bus: EventBus, sku: str, qty: int) -> None:
    if qty <= 0:
        raise ValidationError(f"qty must be positive, got {qty}")
    available = repo.stock(sku)
    if available < qty:
        raise InsufficientStock(f"{sku}: want {qty}, have {available}")
    remaining = available - qty
    repo.set_stock(sku, remaining)
    if remaining <= LOW_STOCK_THRESHOLD:
        bus.publish(events.STOCK_LOW, sku=sku, remaining=remaining)


def release(repo: Repo, sku: str, qty: int) -> None:
    repo.set_stock(sku, repo.stock(sku) + qty)


def restock(repo: Repo, sku: str, qty: int) -> None:
    if qty <= 0:
        raise ValidationError(f"qty must be positive, got {qty}")
    repo.set_stock(sku, repo.stock(sku) + qty)
