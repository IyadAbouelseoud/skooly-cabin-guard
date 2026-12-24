"""One trip-end sweep: stop check, then repeated detections plus sensor context.

The scanner only gathers evidence. It never decides; policy.decide() does.
"""
from __future__ import annotations

from typing import Any, Callable, Optional

from .clock import Clock
from .config import ZoneMap
from .contracts import Reason, ScanEvidence, SensorSnapshot
from .hardware.base import HardwareLink
from .vision.base import PersonDetector

PERSON_LABELS = {"person"}


def _sensor_checks(snap: SensorSnapshot, ev: ScanEvidence, policy: dict[str, Any]) -> None:
    stale_ms = int(policy["sensor_stale_ms"])
    if not snap.bridge_ok:
        ev.bridge_lost = True
        return
    for name in policy["required_sensors"]:
        reading = snap.reading(name)
        if not reading.valid or reading.value is None:
            ev.sensor_issues[name] = Reason.SENSOR_MISSING
        elif reading.age_ms > stale_ms:
            ev.sensor_issues.setdefault(name, Reason.SENSOR_STALE)
    if snap.movement_g.usable(stale_ms) and snap.movement_g.value > float(policy["movement_threshold_g"]):
        ev.motion_detected = True
    if snap.light_rel.usable(stale_ms):
        v = snap.light_rel.value
        ev.light_min = v if ev.light_min is None else min(ev.light_min, v)
    if snap.distance_mm.usable(stale_ms) and snap.distance_mm.value < float(policy["distance_near_mm"]):
        ev.distance_near = True
    if snap.thermo_c.usable(stale_ms):
        ev.temps.append((snap.captured_ms, float(snap.thermo_c.value)))


def wait_for_stop(hw: HardwareLink, clock: Clock, policy: dict[str, Any],
                  on_waiting: Optional[Callable[[], None]] = None) -> bool:
    """True once the bus has been still for the dwell time; False on timeout.

    A missing or stale movement reading never counts as 'still'.
    """
    dwell_ms = int(float(policy["stationary_dwell_s"]) * 1000)
    deadline = clock.now_ms() + int(float(policy["stop_wait_timeout_s"]) * 1000)
    still_since: Optional[int] = None
    announced = False
    while clock.now_ms() <= deadline:
        snap = hw.read_snapshot()
        if not snap.bridge_ok:
            return False  # the caller re-reads the link and reports FAULT, not "still moving"
        mv = snap.movement_g
        still = mv.usable(int(policy["sensor_stale_ms"])) and mv.value <= float(policy["movement_threshold_g"])
        now = clock.now_ms()
        if still:
            still_since = now if still_since is None else still_since
            if now - still_since >= dwell_ms:
                return True
        else:
            still_since = None
            if not announced and on_waiting:
                on_waiting()
                announced = True
        clock.sleep(float(policy["frame_poll_s"]))
    return False


def run_scan(detector: PersonDetector, hw: HardwareLink, zones: ZoneMap, policy: dict[str, Any],
             clock: Clock, temp_history: list[tuple[int, float]] | None = None) -> ScanEvidence:
    ev = ScanEvidence(started_ms=clock.now_ms())
    ev.temps = list(temp_history or [])
    min_frames = int(policy["scan_min_frames"])
    min_ms = int(float(policy["scan_min_duration_s"]) * 1000)
    max_ms = int(float(policy["scan_max_duration_s"]) * 1000)
    max_age = int(policy["frame_max_age_ms"])
    high = float(policy["person_score_high"])
    uncertain = float(policy["person_score_uncertain"])
    min_hits = int(policy["person_min_hits"])
    item_labels, item_score = set(policy["item_labels"]), float(policy["item_score_min"])
    last_seq: Optional[int] = None
    last_new_frame_ms = ev.started_ms

    health = detector.health()
    if not health.get("camera_ok", health.get("ok", False)):
        ev.camera_fault = True
    if not health.get("model_ok", True):
        ev.model_fault = True

    while True:
        now = clock.now_ms()
        elapsed = now - ev.started_ms
        _sensor_checks(hw.read_snapshot(), ev, policy)

        frame = None if (ev.camera_fault or ev.model_fault) else detector.latest_frame()
        if frame is None:
            if not ev.camera_fault and not ev.model_fault and now - last_new_frame_ms > max_age:
                # The detector stopped delivering frames during the scan.
                ev.camera_fault = not detector.health().get("camera_ok", True)
                ev.model_fault = not detector.health().get("model_ok", True)
        elif frame.seq != last_seq:
            last_seq = frame.seq
            last_new_frame_ms = now
            ev.frames_total += 1
            age = now - frame.captured_ms
            if age > max_age or not frame.camera_ok:
                ev.frames_stale += 1
            else:
                ev.frames_valid += 1
                ev.inference_ms.append(frame.inference_ms)
                if frame.frame_luma is not None:
                    ev.luma_min = frame.frame_luma if ev.luma_min is None else min(ev.luma_min, frame.frame_luma)
                for det in frame.detections:
                    zone = zones.zone_for_box(det.box)
                    if det.label in item_labels and det.score >= item_score:
                        ev.item_hits[(zone, det.label)] = ev.item_hits.get((zone, det.label), 0) + 1
                    if det.label not in PERSON_LABELS:
                        continue
                    ev.max_person_score = max(ev.max_person_score, det.score)
                    if det.score >= high:
                        ev.person_hits[zone] = ev.person_hits.get(zone, 0) + 1
                        if sum(ev.person_hits.values()) >= min_hits and ev.first_person_ms is None:
                            ev.first_person_ms = now
                    elif det.score >= uncertain:
                        ev.uncertain_hits[zone] = ev.uncertain_hits.get(zone, 0) + 1
        elif now - last_new_frame_ms > max_age:
            # Same frame again for too long: the stream is frozen.
            ev.frames_total += 1
            ev.frames_stale += 1
            last_new_frame_ms = now

        # Stop early when the answer is already certain, so alerts are fast.
        if ev.first_person_ms is not None:
            break
        if ev.camera_fault or ev.model_fault or ev.bridge_lost or ev.motion_detected:
            break
        if elapsed >= max_ms:
            break
        if elapsed >= min_ms and ev.frames_valid >= min_frames:
            break
        clock.sleep(float(policy["frame_poll_s"]))

    ev.duration_s = (clock.now_ms() - ev.started_ms) / 1000.0
    return ev
