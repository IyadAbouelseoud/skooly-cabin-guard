"""Data contracts shared by the simulator, the board adapters and the policy.

Nothing in this module touches hardware. Every value that comes from a sensor
or the camera carries its own validity and age, because a missing reading is
never the same as a safe reading.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class State(str, Enum):
    IDLE = "IDLE"
    TRIP_ACTIVE = "TRIP_ACTIVE"
    STOP_CHECK = "STOP_CHECK"
    WAIT_FOR_STOP = "WAIT_FOR_STOP"
    SELF_TEST = "SELF_TEST"
    SCANNING = "SCANNING"
    URGENT = "URGENT"
    RECHECK = "RECHECK"
    CLEAR_CANDIDATE = "CLEAR_CANDIDATE"
    FAULT = "FAULT"
    HUMAN_CONFIRMED = "HUMAN_CONFIRMED"
    TRIP_CLOSED = "TRIP_CLOSED"


# States that block normal trip closure until a human acts.
LOCKING_STATES = {State.URGENT, State.RECHECK, State.FAULT}
# States a scan can end in.
DECISION_STATES = {State.URGENT, State.RECHECK, State.CLEAR_CANDIDATE, State.FAULT}


class Reason(str, Enum):
    PERSON_DETECTED = "PERSON_DETECTED"
    PERSON_UNCERTAIN = "PERSON_UNCERTAIN"
    HEAT_RISING = "HEAT_RISING"
    TEMP_HIGH = "TEMP_HIGH"
    LOW_LIGHT = "LOW_LIGHT"
    LENS_BLOCKED = "LENS_BLOCKED"
    CAMERA_STALE = "CAMERA_STALE"
    CAMERA_FAULT = "CAMERA_FAULT"
    MODEL_FAULT = "MODEL_FAULT"
    MOTION_DURING_SCAN = "MOTION_DURING_SCAN"
    NOT_STATIONARY = "NOT_STATIONARY"
    ZONE_NOT_VISIBLE = "ZONE_NOT_VISIBLE"
    SENSOR_MISSING = "SENSOR_MISSING"
    SENSOR_STALE = "SENSOR_STALE"
    DISTANCE_NEAR_OBJECT = "DISTANCE_NEAR_OBJECT"
    ITEM_LEFT = "ITEM_LEFT"
    BRIDGE_LOST = "BRIDGE_LOST"
    INSUFFICIENT_FRAMES = "INSUFFICIENT_FRAMES"
    STORAGE_FAULT = "STORAGE_FAULT"
    ALL_CHECKS_PASSED = "ALL_CHECKS_PASSED"
    ESCALATED = "ESCALATED"


class ZoneStatus(str, Enum):
    PERSON = "person"
    UNCERTAIN = "uncertain"
    CLEAR = "clear"
    NOT_VISIBLE = "not_visible"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Detection:
    label: str
    score: float  # model score, not a calibrated probability
    box: Optional[tuple[float, float, float, float]] = None  # x, y, w, h in frame pixels


@dataclass(frozen=True)
class DetectionFrame:
    seq: int
    captured_ms: int
    inference_ms: float
    detections: tuple[Detection, ...] = ()
    camera_ok: bool = True
    frame_luma: Optional[float] = None  # 0..1 mean brightness, if the adapter can measure it
    model_id: str = "unknown"


@dataclass(frozen=True)
class SensorReading:
    value: Optional[float]
    valid: bool
    age_ms: int

    @staticmethod
    def missing() -> "SensorReading":
        return SensorReading(value=None, valid=False, age_ms=10**9)

    def usable(self, stale_ms: int) -> bool:
        return self.valid and self.value is not None and self.age_ms <= stale_ms


@dataclass(frozen=True)
class SensorSnapshot:
    captured_ms: int
    thermo_c: SensorReading = field(default_factory=SensorReading.missing)
    humidity: SensorReading = field(default_factory=SensorReading.missing)
    light_rel: SensorReading = field(default_factory=SensorReading.missing)  # 0..1 relative to calibration
    distance_mm: SensorReading = field(default_factory=SensorReading.missing)
    movement_g: SensorReading = field(default_factory=SensorReading.missing)  # deviation from 1 g at rest
    bridge_ok: bool = True
    mcu_ok: bool = True

    def reading(self, name: str) -> SensorReading:
        return {
            "thermo": self.thermo_c,
            "humidity": self.humidity,
            "light": self.light_rel,
            "distance": self.distance_mm,
            "movement": self.movement_g,
        }[name]


@dataclass
class ScanEvidence:
    """Everything one trip-end sweep observed. The policy decides from this alone."""

    frames_total: int = 0
    frames_valid: int = 0
    frames_stale: int = 0
    person_hits: dict[str, int] = field(default_factory=dict)  # zone id -> high-score hits
    uncertain_hits: dict[str, int] = field(default_factory=dict)
    item_hits: dict[tuple[str, str], int] = field(default_factory=dict)  # (zone id, label) -> hits
    max_person_score: float = 0.0
    motion_detected: bool = False
    light_min: Optional[float] = None
    luma_min: Optional[float] = None
    distance_near: bool = False
    temps: list[tuple[int, float]] = field(default_factory=list)  # (ms, deg C), history plus scan
    sensor_issues: dict[str, Reason] = field(default_factory=dict)
    camera_fault: bool = False
    model_fault: bool = False
    bridge_lost: bool = False
    duration_s: float = 0.0
    inference_ms: list[float] = field(default_factory=list)
    first_person_ms: Optional[int] = None
    started_ms: int = 0
    not_stationary: bool = False


@dataclass(frozen=True)
class Decision:
    state: State
    reasons: tuple[Reason, ...]
    zones: dict[str, ZoneStatus]
    heat_escalation: bool = False
    items: tuple[tuple[str, str], ...] = ()  # (zone id, label) of things left behind
