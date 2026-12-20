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
        def call(self, name, *args):
            return "not,a,snapshot"

    hw._bridge, hw._error = Fake(), None
    snap = hw.read_snapshot()
    assert not snap.bridge_ok and not snap.thermo_c.valid  # missing is never zero
