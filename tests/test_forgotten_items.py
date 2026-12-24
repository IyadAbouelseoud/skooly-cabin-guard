"""A bag on a seat means the seat is not empty, so a human must look."""
import pytest

from cabinguard.service import ServiceError
from helpers import make_service, run_check


def test_bag_blocks_clear_and_names_the_seat():
    svc, *_ = make_service("bag_left")
    assert run_check(svc) == "RECHECK"
    st = svc.status("en")
    assert st["reasons"] == ["ITEM_LEFT"]
    assert st["items"] == [{"zone": "2A", "label": "backpack"}]


def test_person_wins_over_bag():
    svc, holder, *_ = make_service("person_3B")
    assert run_check(svc) == "URGENT"
    assert svc.status("en")["items"] == []


def test_items_are_cleared_on_the_next_check():
    svc, holder, *_ = make_service("bag_left")
    run_check(svc)
    holder.set("empty")
    assert run_check(svc) == "CLEAR_CANDIDATE" and svc.status("en")["items"] == []


def test_setup_parts_and_test_button():
    svc, holder, hw, _ = make_service("empty")
    parts = svc.setup_info()["parts"]
    assert parts["buzzer"] is True and parts["camera"] is True and parts["ai_model"] is True
    svc.test_outputs()
    assert hw.output_tests == 1
    holder.set("bridge_lost")
    assert svc.setup_info()["parts"]["buzzer"] is None  # unknown, never "ok"
    with pytest.raises(ServiceError):
        svc.test_outputs()


def test_saving_seat_boxes_needs_the_pin_and_valid_boxes(tmp_path):
    svc, *_ = make_service("empty")
    svc.zones_file = tmp_path / "zones.json"
    with pytest.raises(ServiceError) as e:
        svc.save_zones("0000", {"1A": [0, 0, 100, 100]})
    assert e.value.code == "BAD_PIN"
    pin = svc.policy["confirm_pin"]
    for bad in ({"9Z": [0, 0, 9, 9]}, {"1A": [0, 0, 5]}, {"1A": [0, 0, -5, 9]}, {"1A": [600, 0, 100, 9]},
                {"1A": [0, 0, float("nan"), 9]}, {"1A": ["x", 0, 9, 9]}, []):
        with pytest.raises(ServiceError) as e:
            svc.save_zones(pin, bad)
        assert e.value.code == "BAD_ZONES"
    svc.save_zones(pin, {"1A": [10, 20, 100, 110]})
    assert next(z for z in svc.zones.zones if z.id == "1A").rect == (10.0, 20.0, 100.0, 110.0)
    from cabinguard.config import load_zones_file
    assert load_zones_file(svc.zones_file).zones == svc.zones.zones


def test_seat_boxes_cannot_change_during_a_check():
    svc, *_ = make_service("empty")
    svc._busy = True
    with pytest.raises(ServiceError) as e:
        svc.save_zones(svc.policy["confirm_pin"], {"1A": [0, 0, 100, 100]})
    assert e.value.code == "BUSY"
