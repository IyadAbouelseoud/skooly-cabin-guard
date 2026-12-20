"""End-to-end: every simulator scenario ends in its expected state, plus the human gates."""
import pytest

from cabinguard.alerts import PATTERN_FAULT, PATTERN_URGENT, PATTERN_URGENT_ESCALATED
from cabinguard.contracts import State
from cabinguard.service import ServiceError
from cabinguard.sim.scenarios import SCENARIOS
from helpers import make_service, run_check


@pytest.mark.parametrize("name", sorted(SCENARIOS))
def test_scenario_reaches_expected_state(name):
    svc, *_ = make_service(name)
    assert run_check(svc) == SCENARIOS[name].expected, svc.decision


def test_no_fault_scenario_ever_shows_clear():
    for name, sc in SCENARIOS.items():
        if sc.expected != "CLEAR_CANDIDATE":
            svc, *_ = make_service(name)
            assert run_check(svc) != "CLEAR_CANDIDATE", name


def test_clear_requires_pin_then_close():
    svc, *_ = make_service("empty")
    run_check(svc, truth="empty")
    with pytest.raises(ServiceError) as e:
        svc.close_trip()
    assert e.value.code == "TRIP_LOCKED"
    with pytest.raises(ServiceError) as e:
        svc.confirm("0000")
    assert e.value.code == "BAD_PIN"
    svc.confirm(svc.policy["confirm_pin"])
    svc.close_trip()
    assert svc.sm.state == State.TRIP_ACTIVE and svc.trip_id == "DEMO-002"


def test_urgent_needs_hazard_resolved_before_confirm():
    svc, *_ = make_service("person_3B")
    run_check(svc)
    with pytest.raises(ServiceError) as e:
        svc.confirm(svc.policy["confirm_pin"])
    assert e.value.code == "HAZARD_OPEN"
    svc.confirm(svc.policy["confirm_pin"], hazard_resolved=True)
    assert svc.sm.state == State.HUMAN_CONFIRMED


def test_fault_cannot_be_confirmed():
    svc, *_ = make_service("camera_unplugged")
    run_check(svc)
    with pytest.raises(ServiceError):
        svc.confirm(svc.policy["confirm_pin"])


def test_urgent_alert_and_escalation():
    svc, holder, hw, clock = make_service("person_3B")
    run_check(svc)
    assert hw.alert_pattern == PATTERN_URGENT
    assert svc.metrics["detection_to_alert_ms"] is not None
    clock.advance(int(svc.policy["urgent_ack_escalate_s"] * 1000) + 1)
    svc.tick()
    assert svc.escalated and hw.alert_pattern == PATTERN_URGENT_ESCALATED
    types = [e["event_type"] for e in svc.store.all_events()]
    assert "ESCALATED_TO_SCHOOL" in types


def test_acknowledged_alert_does_not_escalate():
    svc, holder, hw, clock = make_service("person_3B")
    run_check(svc)
    svc.acknowledge()
    clock.advance(10 ** 6)
    svc.tick()
    assert not svc.escalated


def test_recheck_after_fixing_the_problem():
    svc, holder, *_ = make_service("dark")
    assert run_check(svc) == "RECHECK"
    holder.set("empty")
    assert run_check(svc) == "CLEAR_CANDIDATE"


def test_bridge_loss_shows_fault_pattern_on_mcu_side():
    """The Python side cannot reach the MCU; the MCU watchdog (sketch) takes over with FAULT."""
    svc, holder, hw, _ = make_service("bridge_lost")
    run_check(svc)
    assert svc.sm.state == State.FAULT and not svc.bridge_ok
    assert PATTERN_FAULT  # documented contract with sketch.ino


def test_every_result_is_logged_with_its_state_and_chain_holds():
    svc, *_ = make_service("person_aisle")
    run_check(svc, truth="person")
    events = svc.store.all_events()
    result = [e for e in events if e["event_type"] == "SCAN_RESULT"][-1]
    assert result["state"] == "URGENT"
    assert result["payload"]["truth"] == "person"
    assert result["payload"]["simulated"] is True
    assert svc.store.verify_chain()[0]


def test_storage_failure_blocks_green():
    svc, *_ = make_service("empty")

    def broken(*a, **k):
        raise OSError("disk full")

    svc.store.append = broken
    assert run_check(svc) == "RECHECK"
    assert svc.decision.reasons[0].value == "STORAGE_FAULT"


def test_status_is_bilingual():
    svc, *_ = make_service("empty")
    run_check(svc)
    en, ar = svc.status("en"), svc.status("ar")
    assert en["state"] == ar["state"] == "CLEAR_CANDIDATE"
    assert en["state_text"] != ar["state_text"]
    assert en["trip_locked"] is True


def test_pin_lockout_after_repeated_failures():
    svc, holder, hw, clock = make_service("empty")
    run_check(svc)
    for _ in range(svc.policy["pin_max_attempts"]):
        with pytest.raises(ServiceError) as e:
            svc.confirm("9999")
        assert e.value.code == "BAD_PIN"
    with pytest.raises(ServiceError) as e:
        svc.confirm(svc.policy["confirm_pin"])  # even the right PIN waits out the lockout
    assert e.value.code == "PIN_LOCKED"
    clock.advance(int(svc.policy["pin_lockout_s"] * 1000) + 1)
    svc.confirm(svc.policy["confirm_pin"])
    assert svc.sm.state == State.HUMAN_CONFIRMED
