from datetime import timedelta

from shopcore import api, services


def place(ctx, customer, lines):
    return api.handle_place_order(ctx, {"customer_id": customer, "lines": [{"sku": s, "qty": q} for s, q in lines]})


def test_points_after_discount_excluding_tax(ctx):
    place(ctx, "c_gold", [("TEE", 4)])
    assert services.loyalty_balance(ctx.repo, "c_gold") == 90
    place(ctx, "c_std", [("MUG", 1)])
    assert services.loyalty_balance(ctx.repo, "c_std") == 12


def test_expiry_uses_shop_clock(ctx, frozen):
    place(ctx, "c_gold", [("TEE", 4)])
    frozen.advance(timedelta(days=364))
    assert services.loyalty_balance(ctx.repo, "c_gold") == 90
    frozen.advance(timedelta(days=2))
    assert services.loyalty_balance(ctx.repo, "c_gold") == 0


def test_partial_expiry(ctx, frozen):
    place(ctx, "c_gold", [("TEE", 4)])
    frozen.advance(timedelta(days=200))
    place(ctx, "c_gold", [("MUG", 2)])
    frozen.advance(timedelta(days=200))
    assert services.loyalty_balance(ctx.repo, "c_gold") == 22


def test_cancel_removes_points(ctx):
    oid = place(ctx, "c_gold", [("TEE", 4)])["body"]["id"]
    api.handle_cancel_order(ctx, {"order_id": oid})
    assert services.loyalty_balance(ctx.repo, "c_gold") == 0


def test_no_orders_zero(ctx):
    assert services.loyalty_balance(ctx.repo, "c_tx") == 0
