# Conventions

## Money

- Represent every amount as `Money`. Construct from cents (`Money(1250)`) or from a decimal string (`Money.parse("12.50")`).
- Use `percent()` for percentage discounts and `scale()` for rates. Both round half-even.
- Use `min()` to cap an amount.
- Never convert money to `float`.

## Events

- Define each event name as a module constant in `events.py`.
- Names are lowercase and dotted: `<aggregate>.<past_tense_verb>`, for example `order.placed`, `inventory.stock_low`.
- Publish with keyword payloads: `bus.publish(events.ORDER_PLACED, order_id=..., ...)`.

## Errors

- Raise a `DomainError` subclass. Give `ValidationError` a `code` when the client needs a specific error code.
- To map a new error type to a status code, add it to `_STATUS_FOR` in `api.py`.

## Order status

- Change status only through `services._transition`, which also records history with the shop clock.

## Idempotency and caches

- Store idempotency keys, caches and registries on the `Repo` instance, never in module-level variables.

## Tests

- Use the `ctx` fixture for a populated world and `frozen` for a controllable clock.
- Test through `api` handlers where the behaviour is client-visible.
