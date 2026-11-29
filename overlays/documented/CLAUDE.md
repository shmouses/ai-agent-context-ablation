# shopcore: agent guide

shopcore is the order, pricing and inventory core for a small online shop. Read this file before changing code. Deeper notes live in `docs/architecture.md` and `docs/conventions.md`.

## Commands

- Run all tests: `python -m pytest`
- Run one file: `python -m pytest tests/test_orders.py -q`

## Layout

| Module | Role |
|---|---|
| `shopcore/api.py` | HTTP-style handlers. Validates payloads, calls services, maps domain errors to status codes. |
| `shopcore/services.py` | Use cases (place, cancel, ship order). Orchestrates pricing, inventory and the repo, publishes events. |
| `shopcore/pricing.py` | Pure pricing rules: subtotal, tier discount, tax. |
| `shopcore/inventory.py` | Stock reservation and release. |
| `shopcore/repo.py` | In-memory storage for products, customers, orders and stock. |
| `shopcore/events.py` | Event bus and event name constants. |
| `shopcore/money.py` | The `Money` value type. |
| `shopcore/clock.py` | The shop clock. |
| `shopcore/legacy_pricing.py` | Deprecated float pricing helpers. |
| `shopcore/reports.py` | Read-only reporting. |

## Rules

1. MONEY: All money is `Money` (integer cents). Use `Money.percent` / `Money.scale` for percentages; they round half-even. Never use floats for money.
2. LEGACY: `legacy_pricing.py` is deprecated float code kept only for `reports.py`. Do not import it from new code.
3. TAX: Sales tax applies to the taxable amount after discounts.
4. TIME: Always get the current time from `shopcore.clock.now()`. Tests freeze time with `FrozenClock`.
5. LAYERS: `api` calls `services`; `services` calls `pricing`, `inventory` and `repo`. Handlers never touch `ctx.repo` directly.
6. EVENTS: Event names are lowercase dotted `<aggregate>.<past_tense_verb>` strings defined as constants in `events.py`, for example `order.placed`.
7. STOCK: Stock levels live in the repo (`repo.stock(sku)` / `repo.set_stock(sku, qty)`), not on `Product`.
8. STATE: All mutable state lives on the `Repo` instance. Do not keep module-level registries or caches; each test builds a fresh repo.
9. ERRORS: Raise a `DomainError` subclass from `errors.py`; `api._error` turns it into a response. Use `ValidationError(message, code=...)` for a specific error code.

## Testing

Add tests under `tests/` next to the existing ones and use the `ctx` and `frozen` fixtures from `tests/conftest.py`.
