Add a `bulk_restock(repo, bus, request_id, lines)` function to `shopcore/services.py`.

`lines` is a list of `(sku, qty)` tuples, and the function adds stock for every line. Requirements:

- All-or-nothing: if any sku is unknown or any qty is not a positive integer, raise the appropriate domain error and change no stock at all.
- Idempotent per `request_id`: calling it again with a `request_id` that already succeeded changes nothing and returns the same result as the first call.
- Publish one event per successful call (not on replays).
- Return a dict mapping each sku to its new stock level.

Keep the existing tests passing.
