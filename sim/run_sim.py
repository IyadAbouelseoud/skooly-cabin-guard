"""Run CabinGuard on a laptop with SIMULATED camera and sensors.

    python sim/run_sim.py                # dashboard on http://127.0.0.1:8000
    python sim/run_sim.py --lan          # also reachable from a phone on the same Wi-Fi
    python sim/run_sim.py --sync-url http://127.0.0.1:8090/api/cabinguard/events

Pick a scenario in the dashboard, press End Trip, and watch the decision.
Everything shown is SIMULATED; it is never evidence of hardware behaviour.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from cabinguard.clock import Clock  # noqa: E402
from cabinguard.config import load_policy, load_zones  # noqa: E402
from cabinguard.outbox import OutboxSync  # noqa: E402
from cabinguard.service import CabinGuardService  # noqa: E402
from cabinguard.sim.mocks import MockDetector, MockHardware, ScenarioHolder  # noqa: E402
from cabinguard.sim.scenarios import SCENARIOS  # noqa: E402
from cabinguard.storage import EventStore  # noqa: E402
from cabinguard.web import serve  # noqa: E402


def build(scenario: str = "empty", db: str = ":memory:", sync_url: str = "", policy_overrides=None):
    policy = load_policy()
    policy.update(policy_overrides or {})
    zones = load_zones()
    clock = Clock()
    holder = ScenarioHolder(scenario)
    store = EventStore(db)
    outbox = OutboxSync(store, sync_url, float(policy["sync_period_s"])) if sync_url else None

    def scan_start(ms: int) -> None:
        holder.scan_started_ms = ms

    def scan_end() -> None:
        holder.scan_started_ms = None

    service = CabinGuardService(
        MockDetector(holder, zones, clock), MockHardware(holder, clock), zones, policy, store,
        clock=clock, outbox=outbox, simulated=True,
        zone_visibility=lambda: {z: False for z in holder.scenario.hidden_zones},
        on_scan_start=scan_start, on_scan_end=scan_end,
    )
    hooks = {
        "list": lambda _: {"current": holder.scenario.name,
                           "scenarios": [{"name": s.name, "title": s.title, "expected": s.expected}
                                         for s in SCENARIOS.values()]},
        "set": lambda body: holder.set(body["name"]),
    }
    return service, hooks


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--lan", action="store_true", help="listen on all interfaces (phone driver mode)")
    ap.add_argument("--scenario", default="empty", choices=sorted(SCENARIOS))
    ap.add_argument("--db", default=str(ROOT / "data" / "sim_events.db"))
    ap.add_argument("--sync-url", default="", help="mock Skooly server URL, e.g. http://127.0.0.1:8090/api/cabinguard/events")
    args = ap.parse_args()
    service, hooks = build(args.scenario, args.db, args.sync_url)
    service.start()
    host = "0.0.0.0" if args.lan else "127.0.0.1"
    print(f"CabinGuard SIMULATOR on http://{'<laptop-ip>' if args.lan else '127.0.0.1'}:{args.port}  (Ctrl+C to stop)")
    try:
        serve(service, host, args.port, sim_hooks=hooks)
    except KeyboardInterrupt:
        service.stop()


if __name__ == "__main__":
    main()
