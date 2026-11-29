from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from shopcore.money import Money


class Tier(str, Enum):
    STANDARD = "standard"
    SILVER = "silver"
    GOLD = "gold"


class OrderStatus(str, Enum):
    PLACED = "placed"
    CANCELLED = "cancelled"
    SHIPPED = "shipped"


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    price: Money
    taxable: bool = True


@dataclass(frozen=True)
class Customer:
    id: str
    name: str
    region: str
    tier: Tier = Tier.STANDARD


@dataclass(frozen=True)
class LineItem:
    sku: str
    qty: int
    unit_price: Money
    taxable: bool

    @property
    def amount(self) -> Money:
        return self.unit_price.times(self.qty)


@dataclass(frozen=True)
class Totals:
    subtotal: Money
    discount: Money
    tax: Money

    @property
    def total(self) -> Money:
        return self.subtotal - self.discount + self.tax


@dataclass
class Order:
    id: str
    customer_id: str
    items: list[LineItem]
    totals: Totals
    created_at: datetime
    status: OrderStatus = OrderStatus.PLACED
    history: list[tuple[datetime, OrderStatus]] = field(default_factory=list)
