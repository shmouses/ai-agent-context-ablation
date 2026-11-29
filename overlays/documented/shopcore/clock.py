"""The shop clock.

Every timestamp in shopcore comes from `now()` in this module. Production uses
the real UTC time; tests install a `FrozenClock` so time-dependent rules (order
history, expiry windows) are deterministic and can be moved forward with
`advance()`.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone


class SystemClock:
    """Real wall-clock time in UTC."""

    def now(self) -> datetime:
        return datetime.now(timezone.utc)


class FrozenClock:
    """A clock that stands still until a test advances it."""

    def __init__(self, at: datetime):
        self._at = at

    def now(self) -> datetime:
        return self._at

    def advance(self, delta: timedelta) -> None:
        """Move the frozen time forward by `delta`."""
        self._at = self._at + delta


# The active clock. Swapped by set_clock() in tests.
_clock: SystemClock | FrozenClock = SystemClock()


def now() -> datetime:
    """Return the current shop time (timezone-aware UTC). Always use this."""
    return _clock.now()


def set_clock(clock: SystemClock | FrozenClock) -> None:
    """Install a clock, typically a FrozenClock in a test fixture."""
    global _clock
    _clock = clock


def reset_clock() -> None:
    """Restore the real system clock."""
    set_clock(SystemClock())
