"""Interface to the MCU side (Modulino sensors and local alert outputs)."""
from __future__ import annotations

from typing import Protocol

from ..contracts import SensorSnapshot


class HardwareLink(Protocol):
    def read_snapshot(self) -> SensorSnapshot: ...

    def set_alert(self, pattern: int) -> bool:
        """Ask the MCU to show an alert pattern. Returns False if the link failed."""
        ...

    def heartbeat(self, counter: int) -> bool: ...

    def health(self) -> dict: ...
