"""Reference solutions, used only to prove each hidden test suite is passable.

Each entry is a list of (relative_path, old, new) text edits applied to a copy of
the base app. `python harness/validate_tasks.py` applies them and runs the
hidden tests; it also checks that the unmodified base fails every hidden suite.
"""

T1 = [
    ("shopcore/pricing.py", "TAX_RATE: dict[str, Decimal] = {",
     'COUPONS: dict[str, tuple[Decimal, Money | None]] = {\n'
     '    "SAVE10": (Decimal("10"), Money(1500)),\n'
     '    "WELCOME5": (Decimal("5"), None),\n'
     '}\n\nTAX_RATE: dict[str, Decimal] = {'),
    ("shopcore/pricing.py", "def compute_totals(tier: Tier, region: str, items: list[LineItem]) -> Totals:\n    gross = subtotal(items)\n    discount = tier_discount(tier, gross)\n",
     "def coupon_discount(code: str, amount: Money) -> Money:\n"
     "    pct, cap = COUPONS[code]\n"
     "    off = amount.percent(pct)\n"
     "    return off if cap is None else off.min(cap)\n\n\n"
     "def compute_totals(tier: Tier, region: str, items: list[LineItem], coupon: str | None = None) -> Totals:\n"
     "    gross = subtotal(items)\n    discount = tier_discount(tier, gross)\n"
     "    if coupon is not None:\n        discount = discount + coupon_discount(coupon, gross - discount)\n"),
    ("shopcore/services.py", "lines: list[tuple[str, int]]) -> Order:\n    if not lines:\n        raise ValidationError(\"order has no lines\", code=\"empty_order\")\n",
     "lines: list[tuple[str, int]], coupon: str | None = None) -> Order:\n    if not lines:\n        raise ValidationError(\"order has no lines\", code=\"empty_order\")\n"
     "    if coupon is not None and coupon not in pricing.COUPONS:\n        raise ValidationError(f\"unknown coupon {coupon}\", code=\"invalid_coupon\")\n"),
    ("shopcore/services.py", "pricing.compute_totals(customer.tier, customer.region, items)",
     "pricing.compute_totals(customer.tier, customer.region, items, coupon)"),
    ("shopcore/api.py", "order = services.place_order(ctx.repo, ctx.bus, customer_id, lines)",
     "coupon = payload.get(\"coupon\")\n        order = services.place_order(ctx.repo, ctx.bus, customer_id, lines, coupon)"),
]

T2 = [
    ("shopcore/pricing.py", "    taxable = subtotal([i for i in items if i.taxable])\n    tax = tax_for(region, taxable)\n",
     "    taxable = subtotal([i for i in items if i.taxable])\n"
     "    if gross.cents:\n        taxable = taxable - discount.scale(Decimal(taxable.cents) / Decimal(gross.cents))\n"
     "    tax = tax_for(region, taxable)\n"),
]

T3 = [
    ("shopcore/models.py", '    SHIPPED = "shipped"\n', '    SHIPPED = "shipped"\n    REFUNDED = "refunded"\n'),
    ("shopcore/models.py", "    status: OrderStatus = OrderStatus.PLACED\n",
     "    status: OrderStatus = OrderStatus.PLACED\n    refunded: Money = field(default_factory=Money.zero)\n"),
    ("shopcore/events.py", 'ORDER_SHIPPED = "order.shipped"\n', 'ORDER_SHIPPED = "order.shipped"\nORDER_REFUNDED = "order.refunded"\n'),
    ("shopcore/services.py", "def get_order(",
     "def refund_order(repo: Repo, bus: EventBus, order_id: str, amount: Money) -> Order:\n"
     "    order = repo.order(order_id)\n"
     "    if order.status not in (OrderStatus.PLACED, OrderStatus.SHIPPED):\n"
     "        raise InvalidTransition(f\"cannot refund order in status {order.status.value}\")\n"
     "    if amount.cents <= 0:\n        raise ValidationError(\"refund must be positive\", code=\"invalid_amount\")\n"
     "    refunded = order.refunded + amount\n"
     "    if refunded > order.totals.total:\n        raise ValidationError(\"refund exceeds total\", code=\"refund_exceeds_total\")\n"
     "    order.refunded = refunded\n"
     "    if refunded == order.totals.total:\n        _transition(order, OrderStatus.REFUNDED)\n"
     "    repo.save_order(order)\n"
     "    bus.publish(events.ORDER_REFUNDED, order_id=order.id, amount_cents=amount.cents)\n"
     "    return order\n\n\ndef get_order("),
    ("shopcore/services.py", "from shopcore.models import LineItem, Order, OrderStatus\n",
     "from shopcore.models import LineItem, Order, OrderStatus\nfrom shopcore.money import Money\n"),
    ("shopcore/api.py", "def _require_str(",
     "def handle_refund_order(ctx: AppContext, payload: dict[str, Any]) -> Response:\n"
     "    try:\n        order_id = _require_str(payload, \"order_id\")\n"
     "        amount = payload.get(\"amount_cents\")\n"
     "        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:\n"
     "            raise ValidationError(\"amount_cents must be a positive integer\", code=\"invalid_amount\")\n"
     "        order = services.refund_order(ctx.repo, ctx.bus, order_id, Money(amount))\n"
     "    except DomainError as err:\n        return _error(err)\n"
     "    return {\"status\": 200, \"body\": {**_order_body(order), \"refunded_cents\": order.refunded.cents}}\n\n\n"
     "def _require_str("),
    ("shopcore/api.py", "from shopcore.models import Order\n", "from shopcore.models import Order\nfrom shopcore.money import Money\n"),
]

T4 = [
    ("shopcore/repo.py", "        self._seq = 0\n", "        self._seq = 0\n        self.restock_requests: dict[str, dict[str, int]] = {}\n"),
    ("shopcore/events.py", 'STOCK_LOW = "inventory.stock_low"\n', 'STOCK_LOW = "inventory.stock_low"\nSTOCK_RESTOCKED = "inventory.restocked"\n'),
    ("shopcore/services.py", "def get_order(",
     "def bulk_restock(repo: Repo, bus: EventBus, request_id: str, lines: list[tuple[str, int]]) -> dict[str, int]:\n"
     "    if request_id in repo.restock_requests:\n        return dict(repo.restock_requests[request_id])\n"
     "    for sku, qty in lines:\n        repo.product(sku)\n"
     "        if not isinstance(qty, int) or qty <= 0:\n            raise ValidationError(f\"qty must be positive, got {qty}\")\n"
     "    for sku, qty in lines:\n        inventory.restock(repo, sku, qty)\n"
     "    result = {sku: repo.stock(sku) for sku, _ in lines}\n"
     "    repo.restock_requests[request_id] = result\n"
     "    bus.publish(events.STOCK_RESTOCKED, request_id=request_id, levels=dict(result))\n"
     "    return dict(result)\n\n\ndef get_order("),
]

T5 = [
    ("shopcore/services.py", "def get_order(",
     "def loyalty_balance(repo: Repo, customer_id: str) -> int:\n"
     "    cutoff = clock.now() - timedelta(days=365)\n"
     "    points = 0\n"
     "    for order in repo.orders_for(customer_id):\n"
     "        if order.status is OrderStatus.CANCELLED or order.created_at < cutoff:\n            continue\n"
     "        points += (order.totals.subtotal - order.totals.discount).cents // 100\n"
     "    return points\n\n\ndef get_order("),
    ("shopcore/services.py", "from __future__ import annotations\n", "from __future__ import annotations\n\nfrom datetime import timedelta\n"),
]

SOLUTIONS = {
    "T1_coupons": T1,
    "T2_tax_bug": T2,
    "T3_refunds": T3,
    "T4_bulk_restock": T4,
    "T5_loyalty": T5,
}
