import math

_TAX = {"CA": 0.0725, "NY": 0.04, "TX": 0.0625, "OR": 0.0}


def round_price(x):
    return math.floor(x * 100 + 0.5) / 100


def apply_coupon(total, pct, cap=None):
    off = round_price(total * pct / 100.0)
    if cap is not None and off > cap:
        off = cap
    return round_price(total - off), off


def calc_tax(amount, region):
    return round_price(amount * _TAX.get(region, 0.0))


def order_total(prices, region, pct=0):
    gross = sum(prices)
    net, _ = apply_coupon(gross, pct)
    return round_price(net + calc_tax(net, region))
