"""Shared builders for tests: a fully simulated service on a FakeClock."""
from cabinguard.clock import FakeClock
from cabinguard.config import load_policy, load_zones
from cabinguard.service import CabinGuardService
from cabinguard.sim.mocks import MockDetector, MockHardware, ScenarioHolder
from cabinguard.storage import EventStore


def make_service(scenario="empty", db=":memory:", **policy_overrides):
    policy = load_policy()
    policy.update(policy_overrides)
    zones = load_zones()
    clock = FakeClock()
    holder = ScenarioHolder(scenario)
    hw = MockHardware(holder, clock)
    det = MockDetector(holder, zones, clock)
    store = EventStore(db)

    def start(ms):
        holder.scan_started_ms = ms

    def end():
        holder.scan_started_ms = None

    svc = CabinGuardService(det, hw, zones, policy, store, clock=clock, simulated=True,
                            zone_visibility=lambda: {z: False for z in holder.scenario.hidden_zones},
                            on_scan_start=start, on_scan_end=end)
    svc.start(background=False)
    return svc, holder, hw, clock


def run_check(svc, truth=None):
    svc.end_trip(truth=truth, background=False)
    return svc.sm.state.value
