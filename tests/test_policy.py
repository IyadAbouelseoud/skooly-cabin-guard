"""Decision rules: every row of the safety table in docs/SAFETY_CASE.md."""
import pytest

from cabinguard.contracts import Reason, ScanEvidence, State
from cabinguard.policy import decide, temperature_rise_c_per_min


def good(**kw):
    ev = ScanEvidence(frames_total=10, frames_valid=10, light_min=0.8, luma_min=0.6,
                      temps=[(0, 27.0), (60000, 27.0)])
    for k, v in kw.items():
        setattr(ev, k, v)
    return ev


def test_all_checks_pass_gives_clear_candidate_only(policy, zones):
    d = decide(good(), zones, policy)
    assert d.state == State.CLEAR_CANDIDATE
    assert d.reasons == (Reason.ALL_CHECKS_PASSED,)
    assert set(v.value for v in d.zones.values()) == {"clear"}


def test_repeated_person_is_urgent(policy, zones):
    d = decide(good(person_hits={"3B": 2}), zones, policy)
    assert d.state == State.URGENT and Reason.PERSON_DETECTED in d.reasons
    assert d.zones["3B"].value == "person"


def test_person_beats_fault(policy, zones):
    """A confirmed person stays URGENT even if the camera then fails."""
    d = decide(good(person_hits={"1A": 3}, camera_fault=True, bridge_lost=True), zones, policy)
    assert d.state == State.URGENT


def test_single_hit_is_not_enough_for_urgent_or_clear(policy, zones):
    d = decide(good(person_hits={"1A": 1}), zones, policy)
    assert d.state == State.RECHECK and Reason.PERSON_UNCERTAIN in d.reasons


def test_person_with_heat_escalates(policy, zones):
    d = decide(good(person_hits={"2A": 2}, temps=[(0, 30.0), (60000, 31.5)]), zones, policy)
    assert d.state == State.URGENT and d.heat_escalation and Reason.HEAT_RISING in d.reasons


@pytest.mark.parametrize("field,reason", [
    ("camera_fault", Reason.CAMERA_FAULT),
    ("model_fault", Reason.MODEL_FAULT),
    ("bridge_lost", Reason.BRIDGE_LOST),
])
def test_faults(policy, zones, field, reason):
    d = decide(good(**{field: True}), zones, policy)
    assert d.state == State.FAULT and reason in d.reasons


@pytest.mark.parametrize("changes,reason", [
    ({"not_stationary": True}, Reason.NOT_STATIONARY),
    ({"motion_detected": True}, Reason.MOTION_DURING_SCAN),
    ({"uncertain_hits": {"3A": 4}}, Reason.PERSON_UNCERTAIN),
    ({"frames_valid": 3}, Reason.INSUFFICIENT_FRAMES),
    ({"frames_total": 10, "frames_stale": 5}, Reason.CAMERA_STALE),
    ({"luma_min": 0.02}, Reason.LENS_BLOCKED),
    ({"light_min": 0.05}, Reason.LOW_LIGHT),
    ({"sensor_issues": {"light": Reason.SENSOR_MISSING}}, Reason.SENSOR_MISSING),
    ({"sensor_issues": {"thermo": Reason.SENSOR_STALE}}, Reason.SENSOR_STALE),
    ({"distance_near": True}, Reason.DISTANCE_NEAR_OBJECT),
    ({"temps": [(0, 38.0), (60000, 38.0)]}, Reason.TEMP_HIGH),
    ({"temps": [(0, 28.0), (60000, 29.0)]}, Reason.HEAT_RISING),
])
def test_any_doubt_is_recheck(policy, zones, changes, reason):
    d = decide(good(**changes), zones, policy)
    assert d.state == State.RECHECK
    assert reason in d.reasons
    assert Reason.ALL_CHECKS_PASSED not in d.reasons


def test_hidden_zone_blocks_clear(policy, zones):
    d = decide(good(), zones.with_visibility({"3B": False}), policy)
    assert d.state == State.RECHECK and Reason.ZONE_NOT_VISIBLE in d.reasons
    assert d.zones["3B"].value == "not_visible"


def test_no_measurements_never_clear(policy, zones):
    """Missing evidence is not evidence of absence."""
    d = decide(ScanEvidence(), zones, policy)
    assert d.state != State.CLEAR_CANDIDATE


def test_temperature_slope():
    assert temperature_rise_c_per_min([]) is None
    assert temperature_rise_c_per_min([(0, 20.0)]) is None
    assert temperature_rise_c_per_min([(5, 20.0), (5, 21.0)]) is None
    assert abs(temperature_rise_c_per_min([(0, 20.0), (60000, 21.0), (120000, 22.0)]) - 1.0) < 1e-9
