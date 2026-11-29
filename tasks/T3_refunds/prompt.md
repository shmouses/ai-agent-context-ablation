Add partial refunds.

Add an API handler `handle_refund_order(ctx, payload)` in `shopcore/api.py`. The payload is `{"order_id": str, "amount_cents": int}`.

Rules:

- Only orders with status `placed` or `shipped` can be refunded. Refunding an order in any other status is rejected with HTTP 409.
- Refunds are cumulative. The total refunded can never exceed the order total; reject with HTTP 400 and error code `refund_exceeds_total`.
- `amount_cents` must be a positive integer, otherwise HTTP 400.
- An unknown order returns HTTP 404.
- When the cumulative refund equals the order total, the order status becomes `refunded`.
- Each successful refund publishes an event.

A successful refund returns HTTP 200 with the order body plus a `refunded_cents` field holding the cumulative refunded amount.

Keep the existing tests passing.
