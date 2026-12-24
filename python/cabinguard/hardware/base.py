"""Interface to the MCU side (Modulino sensors and local alert outputs)."""
from __future__ import annotations

from typing import Optional, Protocol

from ..contracts import SensorSnapshot

# Same order as the bits in get_parts() in sketch/sketch.ino.
PARTS = ("thermo", "distance", "movement", "light", "buzzer", "pixels", "vibro")


class HardwareLink(Protocol):
    def read_snapshot(self) -> SensorSnapshot: ...

    def set_alert(self, pattern: int) -> bool:
        """Ask the MCU to show an alert pattern. Returns False if the link failed."""
        ...

    def heartbeat(self, counter: int) -> bool: ...

    def parts(self) -> dict[str, Optional[bool]]:
        """Which Modulinos answered. None means we could not ask."""
        ...

    def test_outputs(self) -> bool:
        """Lights, beep and vibration for three seconds."""
        ...

    def health(self) -> dict: ...
