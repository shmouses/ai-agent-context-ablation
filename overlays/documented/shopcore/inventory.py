"""Stock operations.

Stock levels are stored in the repo (`repo.stock` / `repo.set_stock`), keyed by
sku. These helpers enforce the stock rules and emit `inventory.stock_low` when
a reservation leaves a sku at or below the threshold.
"""
from __future__ import annotations

from shopcore import events
from shopcore.errors import InsufficientStock, ValidationError
from shopcore.events import EventBus
from shopcore.repo import Repo

# Publish inventory.stock_low when remaining stock drops to this level or below.
LOW_STOCK_THRESHOLD = 3


def reserve(repo: Repo, bus: EventBus, sku: str, qty: int) -> None:
    """Take `qty` units of `sku` out of stock for an order.

    Raises ValidationError for non-positive qty and InsufficientStock when not
    enough units are available. Stock is unchanged when it raises.
    """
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
    """Return `qty` units to stock, for example after a cancellation."""
    repo.set_stock(sku, repo.stock(sku) + qty)


def restock(repo: Repo, sku: str, qty: int) -> None:
    """Add `qty` new units of `sku`. Raises ValidationError for non-positive qty."""
    if qty <= 0:
        raise ValidationError(f"qty must be positive, got {qty}")
    repo.set_stock(sku, repo.stock(sku) + qty)
