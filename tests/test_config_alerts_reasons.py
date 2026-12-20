from cabinguard.alerts import (PATTERN_CONFIRMED, PATTERN_FAULT, PATTERN_URGENT, PATTERN_URGENT_ESCALATED,
                               pattern_for)
from cabinguard.config import zones_from_dict
from cabinguard.contracts import Reason, State
from cabinguard.reasons import REASON_TEXT, STATE_TEXT, explain


def test_zone_lookup_uses_box_centre(zones):
    z = {zz.id: zz for zz in zones.zones}["3B"]
    x, y, w, h = z.rect
    assert zones.zone_for_box((x + 1, y + 1, w - 2, h - 2)) == "3B"
    assert zones.zone_for_box(None) == "UNMAPPED"
    assert zones.zone_for_box((-500, -500, 10, 10)) == "UNMAPPED"


def test_visibility_override_does_not_mutate(zones):
    hidden = zones.with_visibility({"1A": False})
    assert not {z.id: z for z in hidden.zones}["1A"].visible
    assert {z.id: z for z in zones.zones}["1A"].visible


def test_zones_round_trip(zones):
    again = zones_from_dict(zones.as_dict())
    assert [z.id for z in again.zones] == [z.id for z in zones.zones]


def test_every_state_and_reason_has_both_languages():
    for table in (STATE_TEXT, REASON_TEXT):
        for key, text in table.items():
            assert text["en"].strip() and text["ar"].strip(), key
    assert set(REASON_TEXT) == set(Reason)
    assert set(STATE_TEXT) == set(State)
    assert explain([Reason.LOW_LIGHT], "ar")[0] == REASON_TEXT[Reason.LOW_LIGHT]["ar"]


def test_alert_patterns():
    assert pattern_for(State.URGENT) == PATTERN_URGENT
    assert pattern_for(State.URGENT, escalated=True) == PATTERN_URGENT_ESCALATED
    assert pattern_for(State.FAULT) == PATTERN_FAULT
    assert pattern_for(State.HUMAN_CONFIRMED) == PATTERN_CONFIRMED
    for s in State:
        assert isinstance(pattern_for(s), int)
