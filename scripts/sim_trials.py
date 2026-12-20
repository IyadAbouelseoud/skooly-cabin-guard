"""Run every simulator scenario N times (fast, on a fake clock) and write a trials CSV.

    python scripts/sim_trials.py --runs 5 --out results/example_sim_trials.csv

The output is SIMULATED. It proves the decision logic and the reporting pipeline,
never camera or model accuracy. Board trials go through export_events.py instead.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import _common  # noqa: F401
from cabinguard.clock import FakeClock
from cabinguard.config import load_policy, load_zones
from cabinguard.service import CabinGuardService
from cabinguard.sim.mocks import MockDetector, MockHardware, ScenarioHolder
from cabinguard.sim.scenarios import SCENARIOS
from cabinguard.storage import EventStore
from export_events import COLUMNS, rows


def run(runs: int) -> list[dict]:
    out = []
    for name, sc in SCENARIOS.items():
        for i in range(runs):
            clock, holder, zones = FakeClock(start_ms=1_000_000 + i * 7919), ScenarioHolder(name), load_zones()
            svc = CabinGuardService(MockDetector(holder, zones, clock), MockHardware(holder, clock), zones,
                                    load_policy(), EventStore(":memory:"), clock=clock, simulated=True,
                                    zone_visibility=lambda h=holder: {z: False for z in h.scenario.hidden_zones},
                                    on_scan_start=lambda ms, h=holder: setattr(h, "scan_started_ms", ms),
                                    on_scan_end=lambda h=holder: setattr(h, "scan_started_ms", None))
            svc.start(background=False)
            truth = "person" if sc.people and sc.expected == "URGENT" else ("empty" if not sc.people else None)
            svc.end_trip(truth=truth, background=False)
            for r in rows(svc.store):
                r.update(scenario=name, expected=sc.expected, simulated=True)
                out.append(r)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--out", type=Path, default=Path("results/example_sim_trials.csv"))
    args = ap.parse_args()
    data = run(args.runs)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["scenario", "expected"] + COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(data)
    wrong = [r for r in data if r["state"] != r["expected"]]
    print(f"{len(data)} simulated checks, {len(wrong)} ended in an unexpected state -> {args.out}")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
