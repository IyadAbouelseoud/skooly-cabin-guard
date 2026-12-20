"""Alert pattern ids shared with the MCU sketch (sketch/sketch.ino).

Keep this table and the switch statement in the sketch in step.
"""
from __future__ import annotations

from .contracts import State

PATTERN_OFF = 0
PATTERN_READY = 1           # dim white
PATTERN_SCANNING = 2        # blue sweep
PATTERN_URGENT = 3          # red flash + fast beep + vibration
PATTERN_URGENT_ESCALATED = 4  # red strobe + continuous tone + long vibration
PATTERN_RECHECK = 5         # amber + slow beep
PATTERN_CLEAR_CANDIDATE = 6  # cyan pulse, no sound
PATTERN_FAULT = 7           # magenta + triple beep (also the MCU's own watchdog pattern)
PATTERN_CONFIRMED = 8       # solid green, one short beep

STATE_PATTERN = {
    State.IDLE: PATTERN_OFF,
    State.TRIP_ACTIVE: PATTERN_READY,
    State.STOP_CHECK: PATTERN_SCANNING,
    State.WAIT_FOR_STOP: PATTERN_SCANNING,
    State.SELF_TEST: PATTERN_SCANNING,
    State.SCANNING: PATTERN_SCANNING,
    State.URGENT: PATTERN_URGENT,
    State.RECHECK: PATTERN_RECHECK,
    State.CLEAR_CANDIDATE: PATTERN_CLEAR_CANDIDATE,
    State.FAULT: PATTERN_FAULT,
    State.HUMAN_CONFIRMED: PATTERN_CONFIRMED,
    State.TRIP_CLOSED: PATTERN_READY,
}


def pattern_for(state: State, escalated: bool = False, acknowledged: bool = False) -> int:
    if state == State.URGENT and escalated and not acknowledged:
        return PATTERN_URGENT_ESCALATED
    return STATE_PATTERN[state]
