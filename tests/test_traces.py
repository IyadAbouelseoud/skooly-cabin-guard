"""Replay every trace in tests/traces through the real scanner + policy and check its expected state."""
from pathlib import Path

import pytest

from cabinguard.clock import FakeClock
from cabinguard.config import load_policy, load_zones
from cabinguard.service import CabinGuardService
from cabinguard.sim.trace import TraceDetector, TraceHardware, load_trace
from cabinguard.storage import EventStore

TRACES = sorted((Path(__file__).parent / "traces").glob("*.json"))


@pytest.mark.parametrize("path", TRACES, ids=[p.stem for p in TRACES])
def test_trace_replay(path):
    trace = load_trace(path)
    clock = FakeClock()
    svc = CabinGuardService(TraceDetector(trace, clock), TraceHardware(trace, clock), load_zones(),
                            load_policy(), EventStore(":memory:"), clock=clock)
    svc.start(background=False)
    svc.end_trip(background=False)
    assert svc.sm.state.value == trace["expected"], svc.decision
