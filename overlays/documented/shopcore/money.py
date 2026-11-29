"""Money value type.

All amounts in shopcore are `Money`: an integer number of cents plus a currency
code. Using integer cents avoids float drift. Percentages and rates go through
`percent()` and `scale()`, which round half-even (banker's rounding) to the cent.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Decimal


@dataclass(frozen=True, order=True)
class Money:
    """An immutable amount of money in integer cents.

    Instances compare and sort by cents (then currency), so `a <= b` works for
    amounts in the same currency.
    """

    cents: int
    currency: str = "USD"

    @classmethod
    def zero(cls, currency: str = "USD") -> Money:
        """Return a zero amount, the identity for addition."""
        return cls(0, currency)

    @classmethod
    def parse(cls, text: str, currency: str = "USD") -> Money:
        """Parse a decimal string such as "12.50" into Money.

        Raises ValueError when the string has more than two decimal places,
        because shopcore never stores fractions of a cent.
        """
        amount = Decimal(text) * 100
        if amount != amount.to_integral_value():
            raise ValueError(f"sub-cent amount: {text}")
        return cls(int(amount), currency)

    def _same(self, other: Money) -> None:
        # Arithmetic across currencies is always a bug, so fail loudly.
        if self.currency != other.currency:
            raise ValueError(f"currency mismatch: {self.currency} vs {other.currency}")

    def __add__(self, other: Money) -> Money:
        """Add two amounts in the same currency."""
        self._same(other)
        return Money(self.cents + other.cents, self.currency)

    def __sub__(self, other: Money) -> Money:
        """Subtract two amounts in the same currency. The result may be negative."""
        self._same(other)
        return Money(self.cents - other.cents, self.currency)

    def times(self, qty: int) -> Money:
        """Multiply by an integer quantity, for example unit price times qty."""
        return Money(self.cents * qty, self.currency)

    def scale(self, ratio: Decimal) -> Money:
        """Multiply by a Decimal ratio and round half-even to the cent.

        Use this for tax rates: `amount.scale(Decimal("0.0725"))`.
        """
        exact = Decimal(self.cents) * ratio
        # Half-even keeps rounding unbiased across many orders.
        return Money(int(exact.quantize(Decimal(1), rounding=ROUND_HALF_EVEN)), self.currency)

    def percent(self, pct: Decimal | int | str) -> Money:
        """Return `pct` percent of this amount, rounded half-even.

        This is the function to use for every percentage discount or coupon:
        `Money(1010).percent(5)` is 50 cents.
        """
        return self.scale(Decimal(str(pct)) / 100)

    def min(self, other: Money) -> Money:
        """Return the smaller of two amounts. Handy for caps."""
        self._same(other)
        return self if self.cents <= other.cents else other

    def is_negative(self) -> bool:
        """True when the amount is below zero."""
        return self.cents < 0

    def __str__(self) -> str:
        # Format as "12.50 USD"; negative amounts keep a leading minus sign.
        sign = "-" if self.cents < 0 else ""
        whole, frac = divmod(abs(self.cents), 100)
        return f"{sign}{whole}.{frac:02d} {self.currency}"
