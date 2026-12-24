"""Link to the STM32 sketch through the official App Lab Bridge.

`Bridge.call(name, *args)` is Arduino's documented call (app-bricks-py, arduino.app_utils).
Never open /dev/ttyHS1 or Serial1 directly. For the first two or three seconds after a start
the sketch may not answer yet; those calls fail, and the next tick tries again.

The sketch answers `get_snapshot` with a short CSV string (< 256 bytes):
    "t_c,rh,light_rel,dist_mm,move_g,flags,age_ms"
flags bit 0..4 = thermo, light, distance, movement, humidity present and valid.
"""
from __future__ import annotations

import math
import time
from typing import Any, Optional

from ..contracts import SensorReading, SensorSnapshot
from .base import PARTS

CALL_TIMEOUT_S = 2  # the sketch answers in milliseconds; do not let a dead link freeze the app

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

    def _call(self, name: str, *args) -> tuple[bool, Any]:
        """(True, reply) or (False, None). The last error is kept for the setup page."""
        if self._bridge is None:
            return False, None
        try:
            reply = self._bridge.call(name, *args, timeout=CALL_TIMEOUT_S)
        except Exception as exc:  # noqa: BLE001
            self._error = f"{type(exc).__name__}: {exc}"
            return False, None
        self._error = ""
        return True, reply

    def read_snapshot(self) -> SensorSnapshot:
        now = int(time.monotonic() * 1000)
        ok, text = self._call("get_snapshot")
        if ok:
            try:
                return parse_snapshot(text, now)
            except ValueError as exc:  # missing is never zero
                self._error = str(exc)
        return SensorSnapshot(captured_ms=now, bridge_ok=False, mcu_ok=False)

    def parts(self) -> dict[str, Optional[bool]]:
        ok, bits = self._call("get_parts")
        if not ok:
            return dict.fromkeys(PARTS)
        return {name: bool(int(bits) >> i & 1) for i, name in enumerate(PARTS)}

    def set_alert(self, pattern: int) -> bool:
        return self._call("set_alert", int(pattern))[0]

    def test_outputs(self) -> bool:
        return self._call("test_outputs")[0]

    def heartbeat(self, counter: int) -> bool:
        return self._call("heartbeat", int(counter) % 100000)[0]

    def health(self) -> dict:
        return {"ok": self._bridge is not None and not self._error, "detail": self._error or "ok"}
