import pytest

from shopcore import services
from shopcore.errors import NotFound, ValidationError


def stock(ctx):
    return {s: ctx.repo.stock(s) for s in ("MUG", "TEE", "BOOK")}


def test_restock_returns_levels(ctx):
    out = services.bulk_restock(ctx.repo, ctx.bus, "req-1", [("MUG", 5), ("TEE", 2)])
    assert out == {"MUG": 25, "TEE": 12}
    assert stock(ctx) == {"MUG": 25, "TEE": 12, "BOOK": 5}


def test_idempotent_replay(ctx):
    first = services.bulk_restock(ctx.repo, ctx.bus, "req-1", [("MUG", 5)])
    events_after_first = len(ctx.bus.published)
    second = services.bulk_restock(ctx.repo, ctx.bus, "req-1", [("MUG", 5)])
    assert second == first
    assert ctx.repo.stock("MUG") == 25
    assert len(ctx.bus.published) == events_after_first


def test_one_event_per_call(ctx):
    before = len(ctx.bus.published)
    services.bulk_restock(ctx.repo, ctx.bus, "req-1", [("MUG", 1), ("TEE", 1)])
    assert len(ctx.bus.published) == before + 1


def test_unknown_sku_changes_nothing(ctx):
    with pytest.raises(NotFound):
        services.bulk_restock(ctx.repo, ctx.bus, "req-1", [("MUG", 5), ("NOPE", 1)])
    assert stock(ctx) == {"MUG": 20, "TEE": 10, "BOOK": 5}


def test_bad_qty_changes_nothing(ctx):
    with pytest.raises(ValidationError):
        services.bulk_restock(ctx.repo, ctx.bus, "req-1", [("MUG", 5), ("TEE", 0)])
    assert stock(ctx) == {"MUG": 20, "TEE": 10, "BOOK": 5}


def test_failed_request_id_can_be_retried(ctx):
    with pytest.raises(NotFound):
        services.bulk_restock(ctx.repo, ctx.bus, "req-1", [("NOPE", 1)])
    assert services.bulk_restock(ctx.repo, ctx.bus, "req-1", [("MUG", 1)]) == {"MUG": 21}
