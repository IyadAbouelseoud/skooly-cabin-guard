"""Mock detector and mock MCU link driven by a Scenario. SIMULATED data only."""
from __future__ import annotations

import threading
from typing import Optional

from ..clock import Clock
from ..config import ZoneMap
from ..contracts import Detection, DetectionFrame, SensorReading, SensorSnapshot
from ..hardware.base import PARTS
from .scenarios import Scenario, get


class ScenarioHolder:
    """Shared, thread-safe current scenario for both mocks."""

    def __init__(self, scenario: Scenario | str = "empty") -> None:
        self._lock = threading.Lock()
        self._scenario = get(scenario) if isinstance(scenario, str) else scenario
        self.scan_started_ms: Optional[int] = None

    @property
    def scenario(self) -> Scenario:
        with self._lock:
            return self._scenario

    def set(self, scenario: Scenario | str) -> None:
        with self._lock:
            self._scenario = get(scenario) if isinstance(scenario, str) else scenario


def _zone_centre_box(zones: ZoneMap, zone_id: str) -> tuple[float, float, float, float]:
    for z in zones.zones:
        if z.id == zone_id:
            x, y, w, h = z.rect
            return (x + w * 0.25, y + h * 0.1, w * 0.5, h * 0.8)
    return (0.0, 0.0, 10.0, 10.0)


class MockDetector:
    model_id = "SIMULATED-detector"

    def __init__(self, holder: ScenarioHolder, zones: ZoneMap, clock: Clock) -> None:
        self.holder, self.zones, self.clock = holder, zones, clock
        self._seq = 0
        self._last_ms: Optional[int] = None
        self._frozen: Optional[DetectionFrame] = None
        self._started = False

    def start(self) -> None:
        self._started = True

    def stop(self) -> None:
        self._started = False

    def health(self) -> dict:
        s = self.holder.scenario
        ok = self._started and not s.camera_unplugged and not s.model_fault
        detail = "camera unplugged" if s.camera_unplugged else "model failed to load" if s.model_fault else "ok"
        return {"ok": ok, "camera_ok": not s.camera_unplugged, "model_ok": not s.model_fault,
                "model_id": self.model_id, "detail": detail, "simulated": True}

    def latest_frame(self) -> Optional[DetectionFrame]:
        s = self.holder.scenario
        if not self._started or s.camera_unplugged or s.model_fault:
            return None
        now = self.clock.now_ms()
        if s.camera_freezes:
            if self._frozen is None:
                self._frozen = self._make(now, s)
            return self._frozen
        self._frozen = None
        period = int(1000 / s.fps)
        if self._last_ms is None or now - self._last_ms >= period:
            self._last_ms = now
            self._latest = self._make(now, s)
        return self._latest

    def _make(self, now: int, s: Scenario) -> DetectionFrame:
        self._seq += 1
        dets = [Detection("person", score, _zone_centre_box(self.zones, zone)) for zone, score in s.people.items()]
        dets += [Detection(label, 0.6, _zone_centre_box(self.zones, "2A")) for label in s.objects]
        return DetectionFrame(seq=self._seq, captured_ms=now, inference_ms=s.inference_ms,
                              detections=tuple(dets), camera_ok=True, frame_luma=s.luma, model_id=self.model_id)


class MockHardware:
    """Pretends to be the STM32 + Modulinos. Records the alert pattern it was asked to show."""

    def __init__(self, holder: ScenarioHolder, clock: Clock) -> None:
        self.holder, self.clock = holder, clock
        self.alert_pattern = 0
        self.alert_history: list[int] = []
        self.heartbeats = 0
        self.output_tests = 0
        self._t0 = clock.now_ms()

    def read_snapshot(self) -> SensorSnapshot:
        s = self.holder.scenario
        now = self.clock.now_ms()
        if s.bridge_lost:
            return SensorSnapshot(captured_ms=now, bridge_ok=False, mcu_ok=False)

        def r(name: str, value: Optional[float]) -> SensorReading:
            if name in s.missing_sensors or value is None:
                return SensorReading.missing()
            return SensorReading(value=value, valid=True, age_ms=50)

        minutes = (now - self._t0) / 60000.0
        moving = s.moving or (s.moving_during_scan and self.holder.scan_started_ms is not None
                              and now - self.holder.scan_started_ms > 1000)
        return SensorSnapshot(
            captured_ms=now,
            thermo_c=r("thermo", s.temp_c + s.temp_rise_c_per_min * minutes),
            humidity=r("humidity", s.humidity),
            light_rel=r("light", s.light_rel),
            distance_mm=r("distance", s.distance_mm),
            movement_g=r("movement", 0.25 if moving else 0.01),
        )

    def set_alert(self, pattern: int) -> bool:
        if self.holder.scenario.bridge_lost:
            return False
        self.alert_pattern = pattern
        self.alert_history.append(pattern)
        return True

    def parts(self) -> dict[str, Optional[bool]]:
        s = self.holder.scenario
        if s.bridge_lost:
            return dict.fromkeys(PARTS)
        return {p: p not in s.missing_sensors for p in PARTS}

    def test_outputs(self) -> bool:
        if self.holder.scenario.bridge_lost:
            return False
        self.output_tests += 1
        return True

    def heartbeat(self, counter: int) -> bool:
        if self.holder.scenario.bridge_lost:
            return False
        self.heartbeats = counter
        return True

    def health(self) -> dict:
        return {"ok": not self.holder.scenario.bridge_lost, "simulated": True}
