from datetime import datetime, timezone

import pytest

from shopcore import clock
from shopcore.api import AppContext
from shopcore.events import EventBus
from shopcore.models import Customer, Product, Tier
from shopcore.money import Money
from shopcore.repo import Repo


@pytest.fixture
def frozen():
    c = clock.FrozenClock(datetime(2026, 1, 15, 12, 0, tzinfo=timezone.utc))
    clock.set_clock(c)
    yield c
    clock.reset_clock()


@pytest.fixture
def ctx(frozen):
    repo = Repo()
    repo.add_product(Product("MUG", "Mug", Money.parse("12.50")), stock=20)
    repo.add_product(Product("TEE", "T-shirt", Money.parse("25.00")), stock=10)
    repo.add_product(Product("BOOK", "Book", Money.parse("40.00"), taxable=False), stock=5)
    repo.add_customer(Customer("c_std", "Sam", "NY"))
    repo.add_customer(Customer("c_gold", "Gia", "OR", Tier.GOLD))
    repo.add_customer(Customer("c_tx", "Tex", "TX", Tier.SILVER))
    return AppContext(repo=repo, bus=EventBus())
