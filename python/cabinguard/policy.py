"""Deterministic safety policy: ScanEvidence -> Decision.

Order of precedence:
1. A confirmed person is always URGENT, even if something else also failed.
2. A system that cannot see or cannot talk to its sensors is FAULT.
3. Any doubt is RECHECK.
4. Only when every check passes is the result CLEAR_CANDIDATE, and a human must
   still confirm the physical inspection before the trip can close.
"""
from __future__ import annotations

from typing import Any

from .config import ZoneMap
from .contracts import Decision, Reason, ScanEvidence, State, ZoneStatus


def temperature_rise_c_per_min(temps: list[tuple[int, float]]) -> float | None:
    """Least-squares slope of temperature over time, in deg C per minute."""
    if len(temps) < 2:
        return None
    t0 = temps[0][0]
    xs = [(t - t0) / 60000.0 for t, _ in temps]
    ys = [c for _, c in temps]
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx < 1e-9:  # all samples at the same instant
        return None
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    return sxy / sxx


def zone_statuses(evidence: ScanEvidence, zones: ZoneMap, policy: dict[str, Any]) -> dict[str, ZoneStatus]:
    statuses: dict[str, ZoneStatus] = {}
    enough_frames = evidence.frames_valid >= int(policy["scan_min_frames"])
    for zone in zones.zones:
        if evidence.person_hits.get(zone.id, 0) > 0:
            statuses[zone.id] = ZoneStatus.PERSON
        elif evidence.uncertain_hits.get(zone.id, 0) > 0:
            statuses[zone.id] = ZoneStatus.UNCERTAIN
        elif not zone.visible:
            statuses[zone.id] = ZoneStatus.NOT_VISIBLE
        elif enough_frames:
            statuses[zone.id] = ZoneStatus.CLEAR
        else:
            statuses[zone.id] = ZoneStatus.UNKNOWN
    return statuses


def decide(evidence: ScanEvidence, zones: ZoneMap, policy: dict[str, Any]) -> Decision:
    statuses = zone_statuses(evidence, zones, policy)
    reasons: list[Reason] = []
    items = tuple(sorted(k for k, hits in evidence.item_hits.items() if hits >= int(policy["item_min_hits"])))

    rise = temperature_rise_c_per_min(evidence.temps)
    latest_temp = evidence.temps[-1][1] if evidence.temps else None
    heat_rising = rise is not None and rise >= float(policy["temp_rise_c_per_min"])
    temp_high = latest_temp is not None and latest_temp >= float(policy["temp_warning_c"])

    # 1. Person confirmed by repeated high-score detections -> URGENT.
    total_person_hits = sum(evidence.person_hits.values())
    if total_person_hits >= int(policy["person_min_hits"]):
        reasons.append(Reason.PERSON_DETECTED)
        heat = heat_rising or temp_high
        if heat:
            reasons.append(Reason.HEAT_RISING if heat_rising else Reason.TEMP_HIGH)
        return Decision(State.URGENT, tuple(reasons), statuses, heat_escalation=heat, items=items)

    # 2. Cannot see or cannot reach the sensors -> FAULT.
    if evidence.camera_fault:
        reasons.append(Reason.CAMERA_FAULT)
    if evidence.model_fault:
        reasons.append(Reason.MODEL_FAULT)
    if evidence.bridge_lost:
        reasons.append(Reason.BRIDGE_LOST)
    if reasons:
        return Decision(State.FAULT, tuple(reasons), statuses, items=items)

    # 3. Any doubt -> RECHECK.
    if evidence.not_stationary:
        reasons.append(Reason.NOT_STATIONARY)
    if evidence.motion_detected:
        reasons.append(Reason.MOTION_DURING_SCAN)
    if total_person_hits > 0 or evidence.uncertain_hits:
        reasons.append(Reason.PERSON_UNCERTAIN)
    if evidence.frames_valid < int(policy["scan_min_frames"]):
        reasons.append(Reason.INSUFFICIENT_FRAMES)
    if evidence.frames_total and evidence.frames_stale / evidence.frames_total > float(policy["max_stale_frame_ratio"]):
        reasons.append(Reason.CAMERA_STALE)
    if evidence.luma_min is not None and evidence.luma_min < float(policy["frame_luma_min"]):
        reasons.append(Reason.LENS_BLOCKED)
    if evidence.light_min is not None and evidence.light_min < float(policy["light_min_relative"]):
        reasons.append(Reason.LOW_LIGHT)
    if any(s == ZoneStatus.NOT_VISIBLE for s in statuses.values()):
        reasons.append(Reason.ZONE_NOT_VISIBLE)
    for issue in sorted(set(evidence.sensor_issues.values()), key=lambda r: r.value):
        reasons.append(issue)
    if items:
        # A seat with a bag on it is not an empty seat, and a bag can hide a small child.
        reasons.append(Reason.ITEM_LEFT)
    if evidence.distance_near:
        reasons.append(Reason.DISTANCE_NEAR_OBJECT)
    if temp_high or heat_rising:
        # Heat without a person is an environmental warning, never proof of occupancy.
        reasons.append(Reason.TEMP_HIGH if temp_high else Reason.HEAT_RISING)
    if reasons:
        return Decision(State.RECHECK, tuple(dict.fromkeys(reasons)), statuses, items=items)

    # 4. Every check passed -> CLEAR_CANDIDATE (machine assessment only).
    return Decision(State.CLEAR_CANDIDATE, (Reason.ALL_CHECKS_PASSED,), statuses)
