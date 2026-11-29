from shopcore import api


def place(ctx, customer, lines):
    return api.handle_place_order(ctx, {"customer_id": customer, "lines": [{"sku": s, "qty": q} for s, q in lines]})


def refund(ctx, oid, amount):
    return api.handle_refund_order(ctx, {"order_id": oid, "amount_cents": amount})


def test_partial_then_full(ctx):
    oid = place(ctx, "c_std", [("MUG", 2)])["body"]["id"]
    r1 = refund(ctx, oid, 1000)
    assert r1["status"] == 200
    assert r1["body"]["refunded_cents"] == 1000
    assert r1["body"]["status"] == "placed"
    r2 = refund(ctx, oid, 1600)
    assert r2["status"] == 200
    assert r2["body"]["refunded_cents"] == 2600
    assert r2["body"]["status"] == "refunded"


def test_exceeds_total(ctx):
    oid = place(ctx, "c_std", [("MUG", 2)])["body"]["id"]
    refund(ctx, oid, 1000)
    res = refund(ctx, oid, 2000)
    assert res["status"] == 400
    assert res["body"]["error"] == "refund_exceeds_total"
    assert refund(ctx, oid, 1600)["body"]["refunded_cents"] == 2600


def test_shipped_can_be_refunded(ctx):
    oid = place(ctx, "c_std", [("MUG", 2)])["body"]["id"]
    api.handle_ship_order(ctx, {"order_id": oid})
    assert refund(ctx, oid, 500)["status"] == 200


def test_bad_inputs(ctx):
    oid = place(ctx, "c_std", [("MUG", 2)])["body"]["id"]
    assert refund(ctx, oid, 0)["status"] == 400
    assert refund(ctx, oid, -5)["status"] == 400
    assert refund(ctx, oid, "100")["status"] == 400
    assert refund(ctx, "ord_99999", 100)["status"] == 404


def test_cancelled_rejected(ctx):
    oid = place(ctx, "c_std", [("MUG", 2)])["body"]["id"]
    api.handle_cancel_order(ctx, {"order_id": oid})
    assert refund(ctx, oid, 100)["status"] == 409


def test_event_published(ctx):
    oid = place(ctx, "c_std", [("MUG", 2)])["body"]["id"]
    before = len(ctx.bus.published)
    refund(ctx, oid, 100)
    new = ctx.bus.published[before:]
    assert len(new) == 1
    assert "refund" in new[0].name.lower()
    assert new[0].payload.get("order_id") == oid
