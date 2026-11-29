"""Pure pricing rules.

Nothing here touches the repo or the clock; every function takes values and
returns `Money`. The pipeline is: subtotal -> tier discount -> tax on the
taxable amount after discounts. See docs/architecture.md for the full picture.
"""
from __future__ import annotations

from decimal import Decimal

from shopcore.models import LineItem, Tier, Totals
from shopcore.money import Money

# Percentage off the subtotal for each customer tier.
TIER_DISCOUNT_PCT: dict[Tier, Decimal] = {
    Tier.STANDARD: Decimal("0"),
    Tier.SILVER: Decimal("5"),
    Tier.GOLD: Decimal("10"),
}

# Sales tax rate per region. Oregon has no sales tax.
TAX_RATE: dict[str, Decimal] = {
    "CA": Decimal("0.0725"),
    "NY": Decimal("0.04"),
    "TX": Decimal("0.0625"),
    "OR": Decimal("0"),
}


def subtotal(items: list[LineItem]) -> Money:
    """Sum the line amounts (unit price times quantity) of `items`."""
    total = Money.zero()
    for item in items:
        total = total + item.amount
    return total


def tier_discount(tier: Tier, amount: Money) -> Money:
    """Return the tier discount on `amount`, rounded half-even via Money.percent."""
    return amount.percent(TIER_DISCOUNT_PCT[tier])


def tax_for(region: str, taxable: Money) -> Money:
    """Apply the region's sales tax rate to a taxable amount.

    Raises ValueError for a region we do not ship to.
    """
    try:
        rate = TAX_RATE[region]
    except KeyError:
        raise ValueError(f"unsupported region {region}") from None
    return taxable.scale(rate)


def compute_totals(tier: Tier, region: str, items: list[LineItem]) -> Totals:
    """Compute subtotal, discount and tax for an order.

    Sales tax applies to the taxable amount after discounts. Non-taxable lines
    (such as books) are excluded from tax entirely.
    """
    gross = subtotal(items)
    discount = tier_discount(tier, gross)
    # Only taxable lines contribute to the tax base.
    taxable = subtotal([i for i in items if i.taxable])
    tax = tax_for(region, taxable)
    return Totals(subtotal=gross, discount=discount, tax=tax)
