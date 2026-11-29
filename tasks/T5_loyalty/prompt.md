Add a loyalty points program.

When an order is placed, the customer earns 1 point per whole dollar of the order's amount after discounts, excluding tax (for example, $90.89 earns 90 points). Points expire 365 days after the order was placed. Cancelling an order removes the points it earned.

Add `loyalty_balance(repo, customer_id)` to `shopcore/services.py`. It returns the customer's current unexpired points as an int.

Keep the existing tests passing.
