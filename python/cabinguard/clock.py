"""Injectable clock so tests and the simulator can control time."""
from __future__ import annotations

import time
from datetime import datetime, timezone


class Clock:
    def now_ms(self) -> int:
        return int(time.monotonic() * 1000)

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)

    def wall_iso(self) -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")


class FakeClock(Clock):
    """Deterministic clock for tests: sleep() advances time instantly."""

    def __init__(self, start_ms: int = 1_000_000) -> None:
        self._ms = start_ms

    def now_ms(self) -> int:
        return self._ms

    def sleep(self, seconds: float) -> None:
        self._ms += int(round(seconds * 1000))

    def advance(self, ms: int) -> None:
        self._ms += ms

    def wall_iso(self) -> str:
        return "1970-01-01T00:00:00+00:00"
