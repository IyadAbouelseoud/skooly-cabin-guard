"""Export trip-end checks from the event log to a trials CSV.

    python scripts/export_events.py data/events.db results/trials_board.csv

Only SCAN_RESULT events are exported. 'truth' is the label the operator chose
in the dashboard (person / empty) for test trials; unlabelled checks are kept
with an empty truth and ignored by make_results_card.py.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import _common  # noqa: F401
from cabinguard.storage import EventStore

COLUMNS = ["event_id", "trip_id", "created_at", "truth", "state", "reasons", "simulated", "model_id",
           "end_trip_to_alert_ms", "detection_to_alert_ms", "inference_ms_p50", "inference_ms_p95",
           "frames_valid", "scan_duration_s", "max_person_score", "light_min", "luma_min", "temp_rise_c_per_min"]


def rows(store: EventStore):
    for e in store.all_events():
        if e["event_type"] != "SCAN_RESULT":
            continue
        p = e["payload"]
        yield {"event_id": e["id"], "trip_id": e["trip_id"], "created_at": e["wall_time"], "state": e["state"],
               "reasons": "|".join(e["reasons"]), **{k: p.get(k) for k in COLUMNS if k in p}}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("db", type=Path)
    ap.add_argument("out", type=Path)
    args = ap.parse_args()
    store = EventStore(args.db)
    ok, bad, _ = store.verify_chain()
    if not ok:
        print(f"Refusing to export: log chain broken at event #{bad}")
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with args.out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        w.writeheader()
        for r in rows(store):
            w.writerow(r)
            n += 1
    print(f"wrote {n} checks to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
