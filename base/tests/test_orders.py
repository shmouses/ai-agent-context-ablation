from shopcore import api
from shopcore.events import ORDER_CANCELLED, ORDER_PLACED, STOCK_LOW


def place(ctx, customer, lines):
    return api.handle_place_order(ctx, {"customer_id": customer, "lines": [{"sku": s, "qty": q} for s, q in lines]})


def test_place_order_totals(ctx):
    res = place(ctx, "c_std", [("MUG", 2), ("BOOK", 1)])
    assert res["status"] == 201
    body = res["body"]
    assert body["subtotal_cents"] == 6500
    assert body["discount_cents"] == 0
    assert body["tax_cents"] == 100
    assert body["total_cents"] == 6600
    assert ctx.repo.stock("MUG") == 18
    assert ctx.bus.published[-1].name == ORDER_PLACED


def test_gold_discount_no_tax_region(ctx):
    body = place(ctx, "c_gold", [("TEE", 2)])["body"]
    assert body["discount_cents"] == 500
    assert body["tax_cents"] == 0
    assert body["total_cents"] == 4500


def test_insufficient_stock_rolls_back(ctx):
    res = place(ctx, "c_std", [("MUG", 2), ("BOOK", 9)])
    assert res["status"] == 409
    assert ctx.repo.stock("MUG") == 20


def test_validation(ctx):
    assert api.handle_place_order(ctx, {"customer_id": "c_std", "lines": []})["body"]["error"] == "empty_order"
    assert api.handle_place_order(ctx, {"lines": []})["status"] == 400
    assert place(ctx, "nobody", [("MUG", 1)])["status"] == 404


def test_cancel_releases_stock(ctx):
    oid = place(ctx, "c_std", [("TEE", 3)])["body"]["id"]
    res = api.handle_cancel_order(ctx, {"order_id": oid})
    assert res["body"]["status"] == "cancelled"
    assert ctx.repo.stock("TEE") == 10
    assert ctx.bus.published[-1].name == ORDER_CANCELLED
    assert api.handle_cancel_order(ctx, {"order_id": oid})["status"] == 409


def test_low_stock_event(ctx):
    place(ctx, "c_std", [("BOOK", 3)])
    assert any(e.name == STOCK_LOW and e.payload["sku"] == "BOOK" for e in ctx.bus.published)
