"""Trip lifecycle state machine. Illegal transitions raise, so bugs fail loudly."""
from __future__ import annotations

from .contracts import State

S = State
ALLOWED: dict[State, set[State]] = {
    S.IDLE: {S.TRIP_ACTIVE},
    S.TRIP_ACTIVE: {S.STOP_CHECK},
    S.STOP_CHECK: {S.WAIT_FOR_STOP, S.SELF_TEST, S.RECHECK, S.FAULT},
    S.WAIT_FOR_STOP: {S.SELF_TEST, S.RECHECK, S.FAULT},
    S.SELF_TEST: {S.SCANNING, S.RECHECK, S.FAULT},
    S.SCANNING: {S.URGENT, S.RECHECK, S.CLEAR_CANDIDATE, S.FAULT},
    S.CLEAR_CANDIDATE: {S.HUMAN_CONFIRMED, S.STOP_CHECK},
    S.RECHECK: {S.STOP_CHECK, S.HUMAN_CONFIRMED},
    S.URGENT: {S.HUMAN_CONFIRMED, S.STOP_CHECK},
    S.FAULT: {S.RECHECK, S.STOP_CHECK},
    S.HUMAN_CONFIRMED: {S.TRIP_CLOSED},
    S.TRIP_CLOSED: {S.IDLE},
}


class IllegalTransition(RuntimeError):
    pass


class TripStateMachine:
    def __init__(self) -> None:
        self.state = State.IDLE
        self.history: list[tuple[State, State]] = []

    def can(self, target: State) -> bool:
        return target in ALLOWED[self.state]

    def go(self, target: State) -> None:
        if not self.can(target):
            raise IllegalTransition(f"{self.state.value} -> {target.value} is not allowed")
        self.history.append((self.state, target))
        self.state = target
