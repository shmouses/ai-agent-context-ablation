Add coupon support to order placement.

The place-order API (`handle_place_order`) accepts an optional `coupon` field in its payload. Supported codes:

- `SAVE10`: 10% off, capped at $15.00 off.
- `WELCOME5`: 5% off, no cap.

The coupon applies to the amount left after the customer's tier discount, and the coupon amount is added to the order's discount. An unknown coupon code must be rejected with HTTP 400 and error code `invalid_coupon`, and no stock may be reserved for a rejected order.

Keep the existing tests passing.
