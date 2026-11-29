from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Decimal


@dataclass(frozen=True, order=True)
class Money:
    cents: int
    currency: str = "USD"

    @classmethod
    def zero(cls, currency: str = "USD") -> Money:
        return cls(0, currency)

    @classmethod
    def parse(cls, text: str, currency: str = "USD") -> Money:
        amount = Decimal(text) * 100
        if amount != amount.to_integral_value():
            raise ValueError(f"sub-cent amount: {text}")
        return cls(int(amount), currency)

    def _same(self, other: Money) -> None:
        if self.currency != other.currency:
            raise ValueError(f"currency mismatch: {self.currency} vs {other.currency}")

    def __add__(self, other: Money) -> Money:
        self._same(other)
        return Money(self.cents + other.cents, self.currency)

    def __sub__(self, other: Money) -> Money:
        self._same(other)
        return Money(self.cents - other.cents, self.currency)

    def times(self, qty: int) -> Money:
        return Money(self.cents * qty, self.currency)

    def scale(self, ratio: Decimal) -> Money:
        exact = Decimal(self.cents) * ratio
        return Money(int(exact.quantize(Decimal(1), rounding=ROUND_HALF_EVEN)), self.currency)

    def percent(self, pct: Decimal | int | str) -> Money:
        return self.scale(Decimal(str(pct)) / 100)

    def min(self, other: Money) -> Money:
        self._same(other)
        return self if self.cents <= other.cents else other

    def is_negative(self) -> bool:
        return self.cents < 0

    def __str__(self) -> str:
        sign = "-" if self.cents < 0 else ""
        whole, frac = divmod(abs(self.cents), 100)
        return f"{sign}{whole}.{frac:02d} {self.currency}"
