from __future__ import annotations

from decimal import Decimal

from shopcore.models import LineItem, Tier, Totals
from shopcore.money import Money

TIER_DISCOUNT_PCT: dict[Tier, Decimal] = {
    Tier.STANDARD: Decimal("0"),
    Tier.SILVER: Decimal("5"),
    Tier.GOLD: Decimal("10"),
}

TAX_RATE: dict[str, Decimal] = {
    "CA": Decimal("0.0725"),
    "NY": Decimal("0.04"),
    "TX": Decimal("0.0625"),
    "OR": Decimal("0"),
}


def subtotal(items: list[LineItem]) -> Money:
    total = Money.zero()
    for item in items:
        total = total + item.amount
    return total


def tier_discount(tier: Tier, amount: Money) -> Money:
    return amount.percent(TIER_DISCOUNT_PCT[tier])


def tax_for(region: str, taxable: Money) -> Money:
    try:
        rate = TAX_RATE[region]
    except KeyError:
        raise ValueError(f"unsupported region {region}") from None
    return taxable.scale(rate)


def compute_totals(tier: Tier, region: str, items: list[LineItem]) -> Totals:
    gross = subtotal(items)
    discount = tier_discount(tier, gross)
    taxable = subtotal([i for i in items if i.taxable])
    tax = tax_for(region, taxable)
    return Totals(subtotal=gross, discount=discount, tax=tax)
