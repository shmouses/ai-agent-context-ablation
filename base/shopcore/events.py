from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Callable

ORDER_PLACED = "order.placed"
ORDER_CANCELLED = "order.cancelled"
ORDER_SHIPPED = "order.shipped"
STOCK_LOW = "inventory.stock_low"


@dataclass(frozen=True)
class Event:
    name: str
    payload: dict[str, Any]


class EventBus:
    def __init__(self) -> None:
        self._subs: dict[str, list[Callable[[Event], None]]] = defaultdict(list)
        self.published: list[Event] = []

    def subscribe(self, name: str, handler: Callable[[Event], None]) -> None:
        self._subs[name].append(handler)

    def publish(self, name: str, **payload: Any) -> None:
        event = Event(name, payload)
        self.published.append(event)
        for handler in self._subs[name]:
            handler(event)
