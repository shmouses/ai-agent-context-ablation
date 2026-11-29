"""In-memory storage.

`Repo` owns all mutable state in shopcore: products, customers, orders, stock
levels and the order id sequence. Lookups raise `NotFound` instead of returning
None. Add new state (idempotency keys, caches) as attributes here rather than
as module-level variables, so each test's fresh Repo starts clean.
"""
from __future__ import annotations

from shopcore.errors import NotFound
from shopcore.models import Customer, Order, Product


class Repo:
    """A single shop's data. Create one per test or per process."""

    def __init__(self) -> None:
        self._products: dict[str, Product] = {}
        self._customers: dict[str, Customer] = {}
        self._orders: dict[str, Order] = {}
        # Units on hand per sku.
        self._stock: dict[str, int] = {}
        self._seq = 0

    def add_product(self, product: Product, stock: int = 0) -> None:
        """Register a product with an initial stock level."""
        self._products[product.sku] = product
        self._stock[product.sku] = stock

    def add_customer(self, customer: Customer) -> None:
        """Register a customer."""
        self._customers[customer.id] = customer

    def product(self, sku: str) -> Product:
        """Return a product or raise NotFound."""
        try:
            return self._products[sku]
        except KeyError:
            raise NotFound(f"product {sku}") from None

    def customer(self, customer_id: str) -> Customer:
        """Return a customer or raise NotFound."""
        try:
            return self._customers[customer_id]
        except KeyError:
            raise NotFound(f"customer {customer_id}") from None

    def order(self, order_id: str) -> Order:
        """Return an order or raise NotFound."""
        try:
            return self._orders[order_id]
        except KeyError:
            raise NotFound(f"order {order_id}") from None

    def orders_for(self, customer_id: str) -> list[Order]:
        """Return every order of a customer, in creation order."""
        return [o for o in self._orders.values() if o.customer_id == customer_id]

    def save_order(self, order: Order) -> None:
        """Insert or replace an order."""
        self._orders[order.id] = order

    def next_order_id(self) -> str:
        """Allocate the next order id, such as "ord_00001"."""
        self._seq += 1
        return f"ord_{self._seq:05d}"

    def stock(self, sku: str) -> int:
        """Return units on hand. Raises NotFound for an unknown sku."""
        self.product(sku)
        return self._stock[sku]

    def set_stock(self, sku: str, qty: int) -> None:
        """Overwrite units on hand. Raises NotFound for an unknown sku."""
        self.product(sku)
        self._stock[sku] = qty
