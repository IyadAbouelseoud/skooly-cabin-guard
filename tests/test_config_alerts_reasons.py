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


READY = "name: CabinGuard\nbricks:\n  - arduino:object_detection\n"
OURS = "name: CabinGuard\nbricks:\n  - arduino:object_detection: {\n      model: ei-model-1200227-1\n    }\n"


def test_our_own_ai_brings_its_own_score_limits(tmp_path):
    from cabinguard.config import load_policy, policy_for_model
    policy = load_policy()
    (tmp_path / "app.yaml").write_text(OURS, encoding="utf-8")
    mine = policy_for_model(policy, tmp_path / "app.yaml")
    assert mine["person_score_uncertain"] == policy["own_ai"]["person_score_uncertain"] != policy["person_score_uncertain"]
    assert mine["item_score_min"] == policy["own_ai"]["item_score_min"]
    assert mine["person_score_high"] == policy["person_score_high"]


def test_the_ready_ai_keeps_the_normal_score_limits(tmp_path):
    from cabinguard.config import load_policy, policy_for_model
    policy = load_policy()
    (tmp_path / "app.yaml").write_text(READY, encoding="utf-8")
    assert policy_for_model(policy, tmp_path / "app.yaml") == policy
    assert policy_for_model(policy, tmp_path / "missing.yaml") == policy


def test_own_ai_may_only_change_score_limits():
    from cabinguard.config import load_policy
    assert set(load_policy()["own_ai"]) <= {"person_score_uncertain", "person_score_high", "item_score_min"}


def test_a_bag_from_our_own_ai_counts_as_a_forgotten_thing():
    from cabinguard.config import load_policy
    assert "bag" in load_policy()["item_labels"]
