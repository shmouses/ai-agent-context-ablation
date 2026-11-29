# Architecture

## Request flow

```
api.handle_*  ->  services.*  ->  pricing / inventory / repo
                       |
                       +-> events.EventBus.publish
```

1. A handler in `api.py` receives a payload dict. It validates the shape at the boundary (`_require_str`, `_parse_lines`) and raises `ValidationError` for bad input.
2. The handler calls one function in `services.py`. Handlers never read or write `ctx.repo` themselves.
3. The service loads entities from the `Repo`, calls the pure pricing functions, reserves stock through `inventory`, saves, and publishes an event.
4. Any `DomainError` propagates back to the handler, which converts it with `_error` using the `_STATUS_FOR` table (NotFound 404, ValidationError 400, InsufficientStock 409, InvalidTransition 409).

## Pricing pipeline

`pricing.compute_totals(tier, region, items)` produces a `Totals`:

1. `subtotal`: sum of line amounts.
2. `discount`: tier discount (silver 5%, gold 10%) on the subtotal.
3. `tax`: the region rate applied to the taxable amount after discounts. Non-taxable items (for example books) are never taxed.
4. `total` = subtotal - discount + tax (a property on `Totals`).

Percentages go through `Money.percent`, which rounds half-even to the cent.

## State

The `Repo` instance owns every piece of mutable state: products, customers, orders, stock levels and the order id sequence. Nothing is stored in module globals, which is what lets each test build an isolated world from the `ctx` fixture.

## Time

`shopcore.clock.now()` is the only source of the current time. Production uses `SystemClock`; tests install a `FrozenClock` and move it with `advance()`.

## Legacy

`legacy_pricing.py` is the pre-`Money` float implementation. It rounds half-up and drifts on floats. It survives only because `reports.revenue_by_region` still uses `round_price`; it is scheduled for deletion.
