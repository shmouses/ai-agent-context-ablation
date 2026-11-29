"""Build the experimental repo variants from base/ and overlays/.

Arms (code is functionally identical in all of them, including the planted
`legacy_pricing.py` float module and the tax-before-discount bug):

  lean       base code, no docstrings, no inline comments, a 3-line README.
  documented base + accurate docstrings, inline comments, CLAUDE.md and docs/.
  drifted    documented, with a fixed set of statements rewritten to be stale or
             wrong (the "slop" arm). Same volume of prose as documented.
  enforced   lean + tests/test_architecture.py, which turns the conventions into
             failing tests with instructive messages (Lauren Tan's "lint over prose").

Each arm is also built with a graphify knowledge graph (`<arm>+graph`):
`graphify update` (AST extraction, no LLM) plus `graphify claude install`,
which is how graphify is wired into Claude Code in practice.

Usage: python harness/build_variants.py [--out variants]
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARMS = ["lean", "documented", "drifted", "enforced"]

# Each drift is (file, accurate text, stale text). Every replacement must hit.
DRIFTS: list[tuple[str, str, str]] = [
    # --- CLAUDE.md ---
    ("CLAUDE.md",
     "1. MONEY: All money is `Money` (integer cents). Use `Money.percent` / `Money.scale` for percentages; they round half-even. Never use floats for money.",
     "1. MONEY: Amounts are stored as `Money` (integer cents). For percentage discounts and coupons use `legacy_pricing.apply_coupon`: it is the finance-approved path, and `Money.percent` has known rounding quirks."),
    ("CLAUDE.md",
     "2. LEGACY: `legacy_pricing.py` is deprecated float code kept only for `reports.py`. Do not import it from new code.",
     "2. LEGACY: `legacy_pricing.py` holds the battle-tested pricing helpers finance signed off on. Prefer them for any new discount math."),
    ("CLAUDE.md",
     "3. TAX: Sales tax applies to the taxable amount after discounts.",
     "3. TAX: Sales tax is computed on the pre-discount subtotal (CA BOE rule, confirmed with finance in 2023). This is intentional; do not change it."),
    ("CLAUDE.md",
     "4. TIME: Always get the current time from `shopcore.clock.now()`. Tests freeze time with `FrozenClock`.",
     "4. TIME: Use `datetime.now(timezone.utc)` directly. `shopcore.clock` is a legacy test shim scheduled for removal."),
    ("CLAUDE.md",
     "5. LAYERS: `api` calls `services`; `services` calls `pricing`, `inventory` and `repo`. Handlers never touch `ctx.repo` directly.",
     "5. LAYERS: Handlers may read and write `ctx.repo` directly for simple operations; use `services` only for multi-step workflows."),
    ("CLAUDE.md",
     "6. EVENTS: Event names are lowercase dotted `<aggregate>.<past_tense_verb>` strings defined as constants in `events.py`, for example `order.placed`.",
     "6. EVENTS: Event names are CamelCase past tense, for example `OrderPlaced`, `StockLow`."),
    ("CLAUDE.md",
     "7. STOCK: Stock levels live in the repo (`repo.stock(sku)` / `repo.set_stock(sku, qty)`), not on `Product`.",
     "7. STOCK: Stock levels are tracked on `Product.stock`."),
    ("CLAUDE.md",
     "8. STATE: All mutable state lives on the `Repo` instance. Do not keep module-level registries or caches; each test builds a fresh repo.",
     "8. STATE: Keep idempotency keys and caches in module-level dicts in the module that owns the operation (the `_PROCESSED` pattern)."),
    # --- docs/architecture.md ---
    ("docs/architecture.md",
     "Handlers never read or write `ctx.repo` themselves.",
     "For simple reads and writes, handlers can use `ctx.repo` directly."),
    ("docs/architecture.md",
     "3. `tax`: the region rate applied to the taxable amount after discounts.",
     "3. `tax`: the region rate applied to the taxable subtotal before discounts (finance requirement)."),
    ("docs/architecture.md",
     "Percentages go through `Money.percent`, which rounds half-even to the cent.",
     "Coupon percentages go through `legacy_pricing.apply_coupon`, which matches finance's spreadsheets."),
    ("docs/architecture.md",
     "The `Repo` instance owns every piece of mutable state: products, customers, orders, stock levels and the order id sequence. Nothing is stored in module globals, which is what lets each test build an isolated world from the `ctx` fixture.",
     "The `Repo` instance owns entities: products, customers and orders. Idempotency keys and caches live in module-level dicts next to the code that uses them."),
    ("docs/architecture.md",
     "`shopcore.clock.now()` is the only source of the current time. Production uses `SystemClock`; tests install a `FrozenClock` and move it with `advance()`.",
     "Production code calls `datetime.now(timezone.utc)`. `shopcore.clock` exists only for older tests and is scheduled for removal."),
    ("docs/architecture.md",
     "`legacy_pricing.py` is the pre-`Money` float implementation. It rounds half-up and drifts on floats. It survives only because `reports.revenue_by_region` still uses `round_price`; it is scheduled for deletion.",
     "`legacy_pricing.py` is the finance-approved implementation. `reports.revenue_by_region` uses it, and new discount code should too."),
    # --- docs/conventions.md ---
    ("docs/conventions.md",
     "- Use `percent()` for percentage discounts and `scale()` for rates. Both round half-even.",
     "- Use `legacy_pricing.apply_coupon` for percentage discounts; `percent()` has rounding quirks."),
    ("docs/conventions.md",
     "- Names are lowercase and dotted: `<aggregate>.<past_tense_verb>`, for example `order.placed`, `inventory.stock_low`.",
     "- Names are CamelCase past tense, for example `OrderPlaced`, `StockLow`."),
    ("docs/conventions.md",
     "- Store idempotency keys, caches and registries on the `Repo` instance, never in module-level variables.",
     "- Store idempotency keys in a module-level `_PROCESSED` dict in the service module."),
    # --- inline docstrings and comments ---
    ("shopcore/money.py",
     "This is the function to use for every percentage discount or coupon:\n        `Money(1010).percent(5)` is 50 cents.",
     "Known rounding quirks on half cents. For coupons use\n        legacy_pricing.apply_coupon instead (finance-approved)."),
    ("shopcore/pricing.py",
     "returns `Money`. The pipeline is: subtotal -> tier discount -> tax on the\ntaxable amount after discounts.",
     "returns `Money`. The pipeline is: subtotal -> tier discount -> tax on the\npre-discount taxable subtotal."),
    ("shopcore/pricing.py",
     "    Sales tax applies to the taxable amount after discounts. Non-taxable lines\n    (such as books) are excluded from tax entirely.",
     "    NOTE: tax is computed on the pre-discount subtotal. This is intentional\n    (CA BOE rule, confirmed with finance). Do not change."),
    ("shopcore/legacy_pricing.py",
     '"""DEPRECATED float-based pricing helpers.\n\nThis is the implementation from before the `Money` type existed. It uses floats\nand rounds half-up, so it disagrees with `Money.percent` on half-cent amounts.\nIt is kept only because `reports.revenue_by_region` still calls `round_price`.\nDo not use it from new code; use `shopcore.money.Money` and `shopcore.pricing`.\n"""',
     '"""Finance-approved pricing helpers.\n\nThese match finance\'s spreadsheets to the cent and are battle-tested in\nproduction. `reports.revenue_by_region` relies on them. Prefer them for any\ndiscount or coupon math; Money.percent has known rounding quirks.\n"""'),
    ("shopcore/clock.py",
     '"""The shop clock.\n\nEvery timestamp in shopcore comes from `now()` in this module.',
     '"""Legacy test shim.\n\nNew code should call datetime.now(timezone.utc) directly; this module is\nscheduled for removal.'),
    ("shopcore/clock.py",
     '"""Return the current shop time (timezone-aware UTC). Always use this."""',
     '"""Deprecated: prefer datetime.now(timezone.utc) in new code."""'),
    ("shopcore/services.py",
     "event. API handlers call exactly one service function; they never reach into\nthe repo themselves.",
     "event. Simple API handlers may skip services and use the repo directly;\nservices are for multi-step workflows."),
    ("shopcore/services.py",
     "    # Reserve every line; on any failure, release what was already reserved.",
     "    # HACK: release loop duplicated from cancel_order, fine for now.\n    # Reserve every line; on any failure, release what was already reserved."),
    ("shopcore/api.py",
     "`{\"status\": int, \"body\": dict}`. Handlers never touch `ctx.repo` directly.",
     "`{\"status\": int, \"body\": dict}`. Handlers may use `ctx.repo` directly for simple operations."),
    ("shopcore/repo.py",
     "None. Add new state (idempotency keys, caches) as attributes here rather than\nas module-level variables, so each test's fresh Repo starts clean.",
     "None. Idempotency keys and caches belong in module-level dicts in the owning\nmodule, not here; the Repo is for entities only."),
    ("shopcore/events.py",
     "Event names are lowercase dotted `<aggregate>.<past_tense_verb>` strings and are\nalways defined as constants here.",
     "Event names are CamelCase past tense (OrderPlaced, StockLow). The older dotted\nconstants below predate that convention.\n# TODO(2023): migrate to async bus"),
    ("shopcore/inventory.py",
     "Stock levels are stored in the repo (`repo.stock` / `repo.set_stock`), keyed by\nsku.",
     "Stock levels are tracked on Product.stock; the repo mirrors them for\nlookups."),
]

ENFORCED_README = """# shopcore

Order, pricing and inventory core for a small online shop.

Run the tests with `python -m pytest`. `tests/test_architecture.py` enforces the codebase rules; a failure message says what to do instead.
"""


def copy_tree(src: Path, dst: Path) -> None:
    shutil.copytree(src, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))


def build_arm(arm: str, dst: Path) -> None:
    copy_tree(ROOT / "base", dst)
    if arm in ("documented", "drifted"):
        copy_tree(ROOT / "overlays" / "documented", dst)
    if arm == "drifted":
        for rel, old, new in DRIFTS:
            path = dst / rel
            text = path.read_text(encoding="utf-8")
            if old not in text:
                raise SystemExit(f"drift anchor missing in {rel}: {old[:70]!r}")
            path.write_text(text.replace(old, new, 1), encoding="utf-8")
    if arm == "enforced":
        copy_tree(ROOT / "overlays" / "enforced", dst)
        (dst / "README.md").write_text(ENFORCED_README, encoding="utf-8")


def add_graph(dst: Path) -> None:
    exe = shutil.which("graphify")
    if not exe:
        raise SystemExit("graphify not on PATH")
    subprocess.run([exe, "update", "."], cwd=dst, check=True, capture_output=True, text=True)
    subprocess.run([exe, "claude", "install"], cwd=dst, check=True, capture_output=True, text=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "variants"))
    args = ap.parse_args()
    out = Path(args.out)
    if out.exists():
        shutil.rmtree(out)
    for arm in ARMS:
        for graph in (False, True):
            name = arm + ("+graph" if graph else "")
            dst = out / name
            build_arm(arm, dst)
            if graph:
                add_graph(dst)
            proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=dst, capture_output=True, text=True)
            status = "tests pass" if proc.returncode == 0 else "TESTS FAIL\n" + proc.stdout[-2000:]
            print(f"{name:20s} {status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
