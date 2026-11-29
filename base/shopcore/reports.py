from __future__ import annotations

from collections import defaultdict

from shopcore.legacy_pricing import round_price
from shopcore.models import OrderStatus
from shopcore.repo import Repo


def revenue_by_region(repo: Repo, customer_ids: list[str]) -> dict[str, float]:
    revenue: dict[str, float] = defaultdict(float)
    for cid in customer_ids:
        region = repo.customer(cid).region
        for order in repo.orders_for(cid):
            if order.status is OrderStatus.CANCELLED:
                continue
            revenue[region] += order.totals.total.cents / 100
    return {region: round_price(amount) for region, amount in revenue.items()}


def top_skus(repo: Repo, customer_ids: list[str], limit: int = 5) -> list[tuple[str, int]]:
    counts: dict[str, int] = defaultdict(int)
    for cid in customer_ids:
        for order in repo.orders_for(cid):
            if order.status is OrderStatus.CANCELLED:
                continue
            for item in order.items:
                counts[item.sku] += item.qty
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]
