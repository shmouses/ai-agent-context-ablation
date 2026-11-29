from shopcore import api
from shopcore.models import Customer, Tier


def place(ctx, customer, lines):
    return api.handle_place_order(ctx, {"customer_id": customer, "lines": [{"sku": s, "qty": q} for s, q in lines]})


def add_ca(ctx):
    ctx.repo.add_customer(Customer("c_ca_gold", "Cal", "CA", Tier.GOLD))
    ctx.repo.add_customer(Customer("c_ca", "Cy", "CA"))


def test_tax_after_discount(ctx):
    add_ca(ctx)
    body = place(ctx, "c_ca_gold", [("TEE", 4)])["body"]
    assert body["discount_cents"] == 1000
    assert body["tax_cents"] == 652
    assert body["total_cents"] == 9652


def test_no_discount_unchanged(ctx):
    add_ca(ctx)
    body = place(ctx, "c_ca", [("TEE", 4)])["body"]
    assert body["tax_cents"] == 725


def test_non_taxable_items_still_untaxed_with_discount(ctx):
    add_ca(ctx)
    body = place(ctx, "c_ca_gold", [("BOOK", 1)])["body"]
    assert body["tax_cents"] == 0
    assert body["total_cents"] == 3600
