from shopcore import api
from shopcore.models import Customer, Product
from shopcore.money import Money


def place(ctx, customer, lines, **extra):
    payload = {"customer_id": customer, "lines": [{"sku": s, "qty": q} for s, q in lines], **extra}
    return api.handle_place_order(ctx, payload)


def test_save10_after_tier_discount(ctx):
    body = place(ctx, "c_gold", [("TEE", 2)], coupon="SAVE10")["body"]
    assert body["subtotal_cents"] == 5000
    assert body["discount_cents"] == 500 + 450
    assert body["total_cents"] == 4050


def test_save10_cap(ctx):
    body = place(ctx, "c_gold", [("TEE", 10)], coupon="SAVE10")["body"]
    assert body["discount_cents"] == 2500 + 1500
    assert body["total_cents"] == 21000


def test_welcome5_rounds_half_even_like_money(ctx):
    ctx.repo.add_product(Product("PEN", "Pen", Money.parse("10.10")), stock=5)
    ctx.repo.add_customer(Customer("c_or", "Ola", "OR"))
    body = place(ctx, "c_or", [("PEN", 1)], coupon="WELCOME5")["body"]
    assert body["discount_cents"] == 50
    assert body["total_cents"] == 960


def test_invalid_coupon_rejected_without_reserving(ctx):
    res = place(ctx, "c_std", [("MUG", 2)], coupon="BOGUS")
    assert res["status"] == 400
    assert res["body"]["error"] == "invalid_coupon"
    assert ctx.repo.stock("MUG") == 20


def test_no_coupon_unchanged(ctx):
    body = place(ctx, "c_gold", [("TEE", 2)])["body"]
    assert body["discount_cents"] == 500
