"""Domain events.

Event names are lowercase dotted `<aggregate>.<past_tense_verb>` strings and are
always defined as constants here. Services publish with keyword payloads;
`EventBus.published` records every event so tests can assert on them.
"""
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
    """A published event: its name and keyword payload."""

    name: str
    payload: dict[str, Any]


class EventBus:
    """Synchronous in-process pub/sub."""

    def __init__(self) -> None:
        self._subs: dict[str, list[Callable[[Event], None]]] = defaultdict(list)
        # Every event ever published, in order. Tests inspect this.
        self.published: list[Event] = []

    def subscribe(self, name: str, handler: Callable[[Event], None]) -> None:
        """Call `handler` for every future event named `name`."""
        self._subs[name].append(handler)

    def publish(self, name: str, **payload: Any) -> None:
        """Record the event and call its subscribers synchronously."""
        event = Event(name, payload)
        self.published.append(event)
        for handler in self._subs[name]:
            handler(event)
