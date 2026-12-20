"""Link to the STM32 sketch through the official App Lab Bridge.

PROVISIONAL: `from arduino.app_utils import Bridge` and `Bridge.call(name, *args)`
follow public UNO Q examples; confirm against the installed App Lab before the
demo (docs/OPEN_QUESTIONS.md Q3). Never open /dev/ttyHS1 or Serial1 directly.

The sketch answers `get_snapshot` with a short CSV string (< 256 bytes):
    "t_c,rh,light_rel,dist_mm,move_g,flags,age_ms"
flags bit 0..4 = thermo, light, distance, movement, humidity present and valid.
"""
from __future__ import annotations

import math
import time

from ..contracts import SensorReading, SensorSnapshot

FIELDS = ("thermo_c", "humidity", "light_rel", "distance_mm", "movement_g")
FLAG_BITS = {"thermo_c": 0, "light_rel": 1, "distance_mm": 2, "movement_g": 3, "humidity": 4}


def parse_snapshot(text: str, now_ms: int) -> SensorSnapshot:
    parts = [p.strip() for p in str(text).split(",")]
    if len(parts) != 7:
        raise ValueError(f"bad snapshot: {text!r}")
    t_c, rh, light, dist, move, flags, age = parts
    flags_i, age_i = int(flags), int(age)
    values = {"thermo_c": t_c, "humidity": rh, "light_rel": light, "distance_mm": dist, "movement_g": move}

    if age_i < 0:
        raise ValueError(f"bad snapshot age: {text!r}")

    def reading(name: str) -> SensorReading:
        if not (flags_i >> FLAG_BITS[name]) & 1:
            return SensorReading.missing()
        value = float(values[name])
        if not math.isfinite(value):  # nan/inf from a failed sensor read is missing, never a number
            return SensorReading.missing()
        return SensorReading(value, True, age_i)

    return SensorSnapshot(captured_ms=now_ms, **{f: reading(f) for f in FIELDS})


class BridgeHardware:
    def __init__(self) -> None:
        self._bridge = None
        self._error = ""
        try:
            from arduino.app_utils import Bridge  # type: ignore
            self._bridge = Bridge
        except Exception as exc:  # noqa: BLE001
            self._error = f"{type(exc).__name__}: {exc}"

    def _call(self, name: str, *args):
        if self._bridge is None:
            raise RuntimeError(self._error or "Bridge unavailable")
        return self._bridge.call(name, *args)

    def read_snapshot(self) -> SensorSnapshot:
        now = int(time.monotonic() * 1000)
        try:
            return parse_snapshot(self._call("get_snapshot"), now)
        except Exception as exc:  # noqa: BLE001 - missing is never zero
            self._error = f"{type(exc).__name__}: {exc}"
            return SensorSnapshot(captured_ms=now, bridge_ok=False, mcu_ok=False)

    def set_alert(self, pattern: int) -> bool:
        try:
            self._call("set_alert", int(pattern))
            return True
        except Exception as exc:  # noqa: BLE001
            self._error = f"{type(exc).__name__}: {exc}"
            return False

    def heartbeat(self, counter: int) -> bool:
        try:
            self._call("heartbeat", int(counter) % 100000)
            return True
        except Exception as exc:  # noqa: BLE001
            self._error = f"{type(exc).__name__}: {exc}"
            return False

    def health(self) -> dict:
        return {"ok": self._bridge is not None and not self._error, "detail": self._error or "ok"}
