import pytest

from cabinguard.contracts import State
from cabinguard.state_machine import ALLOWED, IllegalTransition, TripStateMachine


def test_every_state_has_rules():
    assert set(ALLOWED) == set(State)


def test_happy_path():
    sm = TripStateMachine()
    for s in (State.TRIP_ACTIVE, State.STOP_CHECK, State.SELF_TEST, State.SCANNING,
              State.CLEAR_CANDIDATE, State.HUMAN_CONFIRMED, State.TRIP_CLOSED, State.IDLE):
        sm.go(s)
    assert sm.state == State.IDLE and len(sm.history) == 8


@pytest.mark.parametrize("start", [State.URGENT, State.RECHECK, State.FAULT, State.CLEAR_CANDIDATE,
                                   State.SCANNING, State.TRIP_ACTIVE])
def test_trip_never_closes_without_human_confirmation(start):
    assert State.TRIP_CLOSED not in ALLOWED[start]


def test_fault_cannot_be_confirmed_directly():
    assert State.HUMAN_CONFIRMED not in ALLOWED[State.FAULT]


def test_scan_cannot_skip_to_clear():
    sm = TripStateMachine()
    sm.go(State.TRIP_ACTIVE)
    with pytest.raises(IllegalTransition):
        sm.go(State.CLEAR_CANDIDATE)
