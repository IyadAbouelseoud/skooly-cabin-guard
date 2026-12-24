"""CabinGuardService: wires detector, MCU link, policy, storage, alerts and outbox.

The same service runs in the laptop simulator (mock adapters) and on the UNO Q
(brick or Edge Impulse detector plus the Bridge link). Only the adapters differ.
"""
from __future__ import annotations

import hmac
import json
import statistics
import threading
from collections import deque
from pathlib import Path
from typing import Any, Callable, Optional

from . import __version__
from .alerts import pattern_for
from .clock import Clock
from .config import ZoneMap
from .contracts import Decision, Reason, ScanEvidence, SensorSnapshot, State, ZoneStatus
from .hardware.base import HardwareLink
from .outbox import OutboxSync
from .policy import decide, temperature_rise_c_per_min
from .reasons import REASON_TEXT, STATE_TEXT
from .scanner import run_scan, wait_for_stop
from .state_machine import TripStateMachine
from .storage import EventStore
from .vision.base import PersonDetector


class ServiceError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code, self.message = code, message


DEMO_ROUTE = {"route": "Demo route J-07 (synthetic)", "school": "Demo school, Jeddah (synthetic)",
              "expected_riders": 18, "alighted_riders": 18, "source": "SYNTHETIC demo manifest, not live Skooly data"}


def _reading(r) -> dict:
    return {"value": r.value, "valid": r.valid, "age_ms": r.age_ms if r.age_ms < 10**8 else None}


class CabinGuardService:
    def __init__(self, detector: PersonDetector, hw: HardwareLink, zones: ZoneMap, policy: dict[str, Any],
                 store: EventStore, clock: Optional[Clock] = None, outbox: Optional[OutboxSync] = None,
                 simulated: bool = False,
                 zone_visibility: Optional[Callable[[], dict[str, bool]]] = None,
                 on_scan_start: Optional[Callable[[int], None]] = None,
                 on_scan_end: Optional[Callable[[], None]] = None,
                 zones_file: Optional[Path] = None) -> None:
        self.detector, self.hw, self.zones, self.policy = detector, hw, zones, policy
        self.store, self.clock, self.outbox = store, clock or Clock(), outbox
        self.simulated = simulated
        self.zone_visibility = zone_visibility or (lambda: {})
        self.on_scan_start, self.on_scan_end = on_scan_start, on_scan_end
        self.zones_file = zones_file  # where the setup page saves the seat boxes
        self.sm = TripStateMachine()
        self._lock = threading.RLock()
        self._busy = False
        self._trip_no = 0
        self.trip_id = ""
        self.decision: Optional[Decision] = None
        self.evidence: Optional[ScanEvidence] = None
        self.metrics: dict[str, Any] = {}
        self.escalated = False
        self.acknowledged = False
        self.urgent_since_ms: Optional[int] = None
        self.last_snapshot: Optional[SensorSnapshot] = None
        self.temp_history: deque[tuple[int, float]] = deque(maxlen=600)
        self._hb = 0
        self.bridge_ok = True
        self._pin_failures = 0
        self._pin_locked_until_ms = 0
        self._tick_thread: Optional[threading.Thread] = None
        self._stop = threading.Event()

    # Lifecycle ----------------------------------------------------------------
    def start(self, background: bool = True) -> None:
        self.detector.start()
        self.new_trip()
        if self.outbox:
            self.outbox.start()
        if background:
            def loop() -> None:
                while not self._stop.wait(float(self.policy["heartbeat_period_s"])):
                    self.tick()
            self._tick_thread = threading.Thread(target=loop, name="cabinguard-tick", daemon=True)
            self._tick_thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self.outbox:
            self.outbox.stop()
        self.detector.stop()

    def new_trip(self) -> None:
        with self._lock:
            self._trip_no += 1
            self.trip_id = f"DEMO-{self._trip_no:03d}"
            self.sm.go(State.TRIP_ACTIVE)
            self.decision, self.evidence, self.metrics = None, None, {}
            self.escalated, self.acknowledged, self.urgent_since_ms = False, False, None
            self._set_alert()
            self._log("TRIP_STARTED", [], {"manifest": DEMO_ROUTE})

    # Helpers ------------------------------------------------------------------
    def _set_alert(self) -> None:
        ok = self.hw.set_alert(pattern_for(self.sm.state, self.escalated, self.acknowledged))
        if not ok:
            self.bridge_ok = False

    def _log(self, event_type: str, reasons: list[str], payload: dict[str, Any], sync: bool = True,
             state: Optional[State] = None) -> int:
        payload = dict(payload, simulated=self.simulated, app_version=__version__)
        return self.store.append(self.trip_id, event_type, (state or self.sm.state).value, reasons, payload,
                                 self.clock.wall_iso(), self.clock.now_ms(), sync=sync)

    def _zones_now(self) -> ZoneMap:
        overrides = self.zone_visibility()
        return self.zones.with_visibility(overrides) if overrides else self.zones

    # Actions -------------------------------------------------------------------
    def end_trip(self, truth: Optional[str] = None, background: bool = True) -> None:
        """Start the trip-end check. truth ('person'/'empty') labels test trials only."""
        with self._lock:
            if self._busy:
                raise ServiceError("BUSY", "A check is already running")
            if self.sm.state not in (State.TRIP_ACTIVE, State.URGENT, State.RECHECK,
                                     State.CLEAR_CANDIDATE, State.FAULT):
                raise ServiceError("BAD_STATE", f"Cannot start a check from {self.sm.state.value}")
            if truth not in (None, "person", "empty"):
                raise ServiceError("BAD_TRUTH", "truth must be 'person' or 'empty'")
            self._busy = True
        if background:
            threading.Thread(target=self._run_check, args=(truth,), name="cabinguard-scan", daemon=True).start()
        else:
            self._run_check(truth)

    def _run_check(self, truth: Optional[str]) -> None:
        t0 = self.clock.now_ms()
        try:
            with self._lock:
                self.escalated, self.acknowledged, self.urgent_since_ms = False, False, None
                self.sm.go(State.STOP_CHECK)
                self._set_alert()

            def waiting() -> None:
                with self._lock:
                    if self.sm.state == State.STOP_CHECK:
                        self.sm.go(State.WAIT_FOR_STOP)

            still = wait_for_stop(self.hw, self.clock, self.policy, on_waiting=waiting)
            if not still:
                bridge_lost = not self.hw.read_snapshot().bridge_ok
                ev = ScanEvidence(started_ms=self.clock.now_ms(), not_stationary=not bridge_lost,
                                  bridge_lost=bridge_lost)
                self._finish(ev, decide(ev, self._zones_now(), self.policy), t0, truth)
                return

            with self._lock:
                self.sm.go(State.SELF_TEST)
            health = self.detector.health()
            snap = self.hw.read_snapshot()
            if not health.get("ok", False) or not snap.bridge_ok:
                ev = ScanEvidence(started_ms=self.clock.now_ms(),
                                  camera_fault=not health.get("camera_ok", health.get("ok", False)),
                                  model_fault=not health.get("model_ok", True),
                                  bridge_lost=not snap.bridge_ok)
                self._finish(ev, decide(ev, self._zones_now(), self.policy), t0, truth)
                return

            with self._lock:
                self.sm.go(State.SCANNING)
                self._set_alert()
            if self.on_scan_start:
                self.on_scan_start(self.clock.now_ms())
            zones = self._zones_now()
            ev = run_scan(self.detector, self.hw, zones, self.policy, self.clock, list(self.temp_history))
            self._finish(ev, decide(ev, zones, self.policy), t0, truth)
        finally:
            if self.on_scan_end:
                self.on_scan_end()
            with self._lock:
                self._busy = False

    def _finish(self, ev: ScanEvidence, decision: Decision, t0: int, truth: Optional[str]) -> None:
        infer = sorted(ev.inference_ms)
        p95 = infer[max(0, int(round(0.95 * len(infer))) - 1)] if infer else None
        payload = {
            "truth": truth,
            "zones": {k: v.value for k, v in decision.zones.items()},
            "frames_total": ev.frames_total, "frames_valid": ev.frames_valid, "frames_stale": ev.frames_stale,
            "max_person_score": round(ev.max_person_score, 3),
            "inference_ms_p50": round(statistics.median(infer), 1) if infer else None,
            "inference_ms_p95": round(p95, 1) if p95 is not None else None,
            "scan_duration_s": round(ev.duration_s, 2),
            "light_min": ev.light_min, "luma_min": ev.luma_min,
            "temp_rise_c_per_min": temperature_rise_c_per_min(ev.temps),
            "model_id": self.detector.health().get("model_id", "unknown"),
            "heat_escalation": decision.heat_escalation,
            "items": [f"{label} at {zone}" for zone, label in decision.items],
        }
        with self._lock:
            alert_ms = self.clock.now_ms()
            metrics = {
                "end_trip_to_alert_ms": alert_ms - t0,
                "detection_to_alert_ms": (alert_ms - ev.first_person_ms) if ev.first_person_ms else None,
                **{k: payload[k] for k in ("inference_ms_p50", "inference_ms_p95", "frames_valid", "scan_duration_s")},
            }
            payload.update(metrics)
            try:
                # Record the result before showing it: a result that cannot be recorded is not trusted.
                self._log("SCAN_RESULT", [r.value for r in decision.reasons], payload, state=decision.state)
            except Exception:  # noqa: BLE001 - any storage failure blocks a green result
                if decision.state == State.CLEAR_CANDIDATE:
                    decision = Decision(State.RECHECK, (Reason.STORAGE_FAULT,), decision.zones)
            self.sm.go(decision.state)
            self._set_alert()
            self.decision, self.evidence, self.metrics = decision, ev, metrics
            if decision.state == State.URGENT:
                self.urgent_since_ms = alert_ms

    def acknowledge(self) -> None:
        with self._lock:
            if self.sm.state != State.URGENT:
                raise ServiceError("BAD_STATE", "Only an URGENT alert can be acknowledged")
            self.acknowledged = True
            self._set_alert()
            self._log("ALERT_ACKNOWLEDGED", [], {})

    def _check_pin(self, pin: str) -> None:
        now = self.clock.now_ms()
        if now < self._pin_locked_until_ms:
            wait_s = (self._pin_locked_until_ms - now + 999) // 1000
            raise ServiceError("PIN_LOCKED", f"Too many wrong PINs. Try again in {wait_s} s")
        if not hmac.compare_digest(str(pin), str(self.policy["confirm_pin"])):
            self._pin_failures += 1
            locked = self._pin_failures >= int(self.policy.get("pin_max_attempts", 5))
            if locked:
                self._pin_failures = 0
                self._pin_locked_until_ms = now + int(float(self.policy.get("pin_lockout_s", 60)) * 1000)
            self._log("CONFIRM_REJECTED", [], {"why": "wrong PIN", "locked_out": locked}, sync=locked)
            raise ServiceError("BAD_PIN", "Wrong PIN")
        self._pin_failures = 0

    def confirm(self, pin: str, hazard_resolved: bool = False) -> None:
        with self._lock:
            self._check_pin(pin)
            if self.sm.state == State.FAULT:
                raise ServiceError("BAD_STATE", "Fix the fault and run a recheck before confirming")
            if self.sm.state == State.URGENT and not hazard_resolved:
                raise ServiceError("HAZARD_OPEN", "Confirm the person has been helped off the bus first")
            if not self.sm.can(State.HUMAN_CONFIRMED):
                raise ServiceError("BAD_STATE", f"Cannot confirm from {self.sm.state.value}")
            previous = self.sm.state.value
            self.sm.go(State.HUMAN_CONFIRMED)
            self._set_alert()
            self._log("HUMAN_CONFIRMED", [], {"previous_state": previous, "hazard_resolved": hazard_resolved,
                                              "human_ack": True})

    def close_trip(self) -> None:
        with self._lock:
            if self.sm.state != State.HUMAN_CONFIRMED:
                raise ServiceError("TRIP_LOCKED", "A human must confirm the physical inspection first")
            self.sm.go(State.TRIP_CLOSED)
            self._log("TRIP_CLOSED", [], {})
            self.sm.go(State.IDLE)
        self.new_trip()

    # Setup page ------------------------------------------------------------------
    def setup_info(self) -> dict[str, Any]:
        """One tick or cross per part, so a loose cable is found in seconds. None means unknown."""
        health = self.detector.health()
        return {"parts": {**self.hw.parts(), "camera": bool(health.get("camera_ok")),
                          "ai_model": bool(health.get("model_ok"))},
                "detail": {"camera_ai": health.get("detail", ""), "board": self.hw.health().get("detail", "")},
                "zone_map": self.zones.as_dict()}

    def test_outputs(self) -> None:
        """Lights, beep and vibration for three seconds."""
        with self._lock:
            if self._busy or self.sm.state != State.TRIP_ACTIVE:
                raise ServiceError("BAD_STATE", "Close the current check first")
        if not self.hw.test_outputs():
            raise ServiceError("BRIDGE", "The Arduino side did not answer")

    def save_zones(self, pin: str, rects: Any) -> None:
        with self._lock:
            if self._busy:
                raise ServiceError("BUSY", "A check is running")
            self._check_pin(pin)
            try:
                zones = self.zones.with_rects(rects)
            except ValueError as exc:
                raise ServiceError("BAD_ZONES", str(exc)) from exc
            if self.zones_file:
                self.zones_file.parent.mkdir(parents=True, exist_ok=True)
                self.zones_file.write_text(json.dumps(zones.as_dict(), indent=2), encoding="utf-8")
            self.zones = zones
            self._log("SEAT_MAP_CHANGED", [], {"zones": sorted(rects)})

    def view_jpeg(self) -> Optional[bytes]:
        make = getattr(self.detector, "view_jpeg", None)
        return make() if make else None

    # Periodic work ---------------------------------------------------------------
    def tick(self) -> None:
        self._hb += 1
        hb_ok = self.hw.heartbeat(self._hb)
        snap = self.hw.read_snapshot()
        now = self.clock.now_ms()
        with self._lock:
            self.last_snapshot = snap
            self.bridge_ok = hb_ok and snap.bridge_ok
            if snap.thermo_c.usable(int(self.policy["sensor_stale_ms"])):
                self.temp_history.append((snap.captured_ms, float(snap.thermo_c.value)))
            horizon = now - int(float(self.policy["temp_history_s"]) * 1000)
            while self.temp_history and self.temp_history[0][0] < horizon:
                self.temp_history.popleft()
            if (self.sm.state == State.URGENT and not self.acknowledged and not self.escalated
                    and self.urgent_since_ms is not None
                    and now - self.urgent_since_ms >= float(self.policy["urgent_ack_escalate_s"]) * 1000):
                self.escalated = True
                self._set_alert()
                self._log("ESCALATED_TO_SCHOOL", [Reason.ESCALATED.value],
                          {"seconds_unacknowledged": (now - self.urgent_since_ms) / 1000})

    # Read model for the dashboard ----------------------------------------------------
    def status(self, lang: str = "en") -> dict[str, Any]:
        with self._lock:
            d = self.decision
            snap = self.last_snapshot
            zone_status = {z.id: ZoneStatus.UNKNOWN.value for z in self.zones.zones}
            if d:
                zone_status.update({k: v.value for k, v in d.zones.items()})
            ok, bad, n = self.store.verify_chain()
            return {
                "app_version": __version__,
                "simulated": self.simulated,
                "trip_id": self.trip_id,
                "manifest": DEMO_ROUTE,
                "state": self.sm.state.value,
                "state_text": STATE_TEXT[self.sm.state][lang],
                "busy": self._busy,
                "reasons": [r.value for r in d.reasons] if d else [],
                "reason_text": [REASON_TEXT[r][lang] for r in d.reasons] if d else [],
                "items": [{"zone": z, "label": label} for z, label in d.items] if d else [],
                "heat_escalation": bool(d and d.heat_escalation),
                "escalated": self.escalated,
                "acknowledged": self.acknowledged,
                "trip_locked": self.sm.state != State.HUMAN_CONFIRMED,
                "zones": zone_status,
                "zone_map": self._zones_now().as_dict(),
                "metrics": self.metrics,
                "sensors": None if snap is None else {
                    "thermo_c": _reading(snap.thermo_c), "humidity": _reading(snap.humidity),
                    "light_rel": _reading(snap.light_rel), "distance_mm": _reading(snap.distance_mm),
                    "movement_g": _reading(snap.movement_g),
                },
                "temp_rise_c_per_min": temperature_rise_c_per_min(list(self.temp_history)),
                "bridge_ok": self.bridge_ok,
                "detector": self.detector.health(),
                "outbox": self.outbox.status() if self.outbox else {"configured": False,
                                                                     "pending": self.store.pending_count()},
                "log_chain": {"ok": ok, "first_bad_event": bad, "events": n},
            }
