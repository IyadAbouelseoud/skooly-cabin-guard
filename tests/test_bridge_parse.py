from cabinguard.hardware.bridge import parse_snapshot


def test_parse_all_valid():
    s = parse_snapshot("27.5,45.0,0.800,1200,0.010,31,40", 1000)
    assert s.thermo_c.value == 27.5 and s.thermo_c.valid
    assert s.distance_mm.value == 1200 and s.movement_g.value == 0.01
    assert s.bridge_ok


def test_flags_mark_missing_sensors():
    s = parse_snapshot("27.5,45.0,0.800,1200,0.010,1,40", 1000)  # only thermo valid
    assert s.thermo_c.valid
    assert not s.light_rel.valid and not s.distance_mm.valid and not s.movement_g.valid


def test_garbage_raises_and_adapter_reports_bridge_fault():
    import pytest
    from cabinguard.hardware.bridge import BridgeHardware

    with pytest.raises(ValueError):
        parse_snapshot("not,a,snapshot", 1000)
    hw = BridgeHardware.__new__(BridgeHardware)

    class Fake:
        def call(self, name, *args, timeout=None):
            return "not,a,snapshot"

    hw._bridge, hw._error = Fake(), None
    snap = hw.read_snapshot()
    assert not snap.bridge_ok and not snap.thermo_c.valid  # missing is never zero


class FakeBridge:
    def __init__(self, replies):
        self.replies, self.calls = replies, []

    def call(self, name, *args, **kw):
        self.calls.append((name, *args))
        reply = self.replies[name]
        if isinstance(reply, Exception):
            raise reply
        return reply


def hardware(replies):
    from cabinguard.hardware.bridge import BridgeHardware
    hw = BridgeHardware()
    hw._bridge = FakeBridge(replies)
    return hw


def test_parts_bitmask_names_the_missing_part():
    hw = hardware({"get_parts": 0b1011111})
    assert hw.parts() == {"thermo": True, "distance": True, "movement": True, "light": True,
                          "buzzer": True, "pixels": False, "vibro": True}


def test_parts_are_unknown_when_the_board_does_not_answer():
    hw = hardware({"get_parts": TimeoutError("no reply")})
    assert set(hw.parts().values()) == {None}


def test_health_recovers_after_a_failed_call():
    hw = hardware({"get_snapshot": TimeoutError("booting"), "heartbeat": True})
    assert hw.read_snapshot().bridge_ok is False and hw.health()["ok"] is False
    hw._bridge.replies["get_snapshot"] = "25,40,0.8,900,0.01,31,40"
    assert hw.read_snapshot().bridge_ok and hw.health()["ok"]


def test_output_test_reaches_the_sketch():
    hw = hardware({"test_outputs": True})
    assert hw.test_outputs() and hw._bridge.calls == [("test_outputs",)]


def test_sketch_and_python_agree_on_names_and_numbers():
    """The two halves of the app live in different languages; this keeps them in step."""
    import re
    from pathlib import Path

    from cabinguard import alerts
    from cabinguard.config import load_policy
    from cabinguard.hardware.base import PARTS

    ino = (Path(__file__).resolve().parents[1] / "sketch" / "sketch.ino").read_text(encoding="utf-8")
    provided = set(re.findall(r'Bridge\.provide_safe\("(\w+)"', ino))
    assert provided == {"get_snapshot", "get_parts", "set_alert", "test_outputs", "heartbeat"}
    for name, value in re.findall(r"P_(\w+) = (\d+)", ino):
        assert getattr(alerts, f"PATTERN_{name}") == int(value), name
    assert int(re.search(r"HEARTBEAT_TIMEOUT_MS = (\d+)", ino)[1]) == load_policy()["heartbeat_timeout_ms"]
    order = re.search(r"get_parts\(\) \{(.*?)\n\}", ino, re.S)[1]
    assert [m.lower() for m in re.findall(r"ok(\w+)", order)] == list(PARTS)
