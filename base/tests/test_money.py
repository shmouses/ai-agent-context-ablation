from decimal import Decimal

import pytest

from shopcore.money import Money


def test_parse_and_str():
    assert Money.parse("12.50").cents == 1250
    assert str(Money(-305)) == "-3.05 USD"


def test_parse_rejects_sub_cent():
    with pytest.raises(ValueError):
        Money.parse("1.005")


def test_percent_rounds_half_even():
    assert Money(1010).percent(5).cents == 50
    assert Money(1030).percent(5).cents == 52


def test_scale():
    assert Money(10000).scale(Decimal("0.0725")).cents == 725


def test_currency_mismatch():
    with pytest.raises(ValueError):
        Money(1, "USD") + Money(1, "EUR")
