from __future__ import annotations

from shopcore.errors import NotFound
from shopcore.models import Customer, Order, Product


class Repo:
    def __init__(self) -> None:
        self._products: dict[str, Product] = {}
        self._customers: dict[str, Customer] = {}
        self._orders: dict[str, Order] = {}
        self._stock: dict[str, int] = {}
        self._seq = 0

    def add_product(self, product: Product, stock: int = 0) -> None:
        self._products[product.sku] = product
        self._stock[product.sku] = stock

    def add_customer(self, customer: Customer) -> None:
        self._customers[customer.id] = customer

    def product(self, sku: str) -> Product:
        try:
            return self._products[sku]
        except KeyError:
            raise NotFound(f"product {sku}") from None

    def customer(self, customer_id: str) -> Customer:
        try:
            return self._customers[customer_id]
        except KeyError:
            raise NotFound(f"customer {customer_id}") from None

    def order(self, order_id: str) -> Order:
        try:
            return self._orders[order_id]
        except KeyError:
            raise NotFound(f"order {order_id}") from None

    def orders_for(self, customer_id: str) -> list[Order]:
        return [o for o in self._orders.values() if o.customer_id == customer_id]

    def save_order(self, order: Order) -> None:
        self._orders[order.id] = order

    def next_order_id(self) -> str:
        self._seq += 1
        return f"ord_{self._seq:05d}"

    def stock(self, sku: str) -> int:
        self.product(sku)
        return self._stock[sku]

    def set_stock(self, sku: str, qty: int) -> None:
        self.product(sku)
        self._stock[sku] = qty
