"""DEPRECATED float-based pricing helpers.

This is the implementation from before the `Money` type existed. It uses floats
and rounds half-up, so it disagrees with `Money.percent` on half-cent amounts.
It is kept only because `reports.revenue_by_region` still calls `round_price`.
Do not use it from new code; use `shopcore.money.Money` and `shopcore.pricing`.
"""
import math

# Old tax table, duplicated from pricing.TAX_RATE as floats.
_TAX = {"CA": 0.0725, "NY": 0.04, "TX": 0.0625, "OR": 0.0}


def round_price(x):
    """Round a float dollar amount half-up to two decimals."""
    return math.floor(x * 100 + 0.5) / 100


def apply_coupon(total, pct, cap=None):
    """Old float coupon math. Superseded by Money.percent and Money.min."""
    off = round_price(total * pct / 100.0)
    if cap is not None and off > cap:
        off = cap
    return round_price(total - off), off


def calc_tax(amount, region):
    """Old float tax math. Superseded by pricing.tax_for."""
    return round_price(amount * _TAX.get(region, 0.0))


def order_total(prices, region, pct=0):
    """Old float order total. Superseded by pricing.compute_totals."""
    gross = sum(prices)
    net, _ = apply_coupon(gross, pct)
    return round_price(net + calc_tax(net, region))
