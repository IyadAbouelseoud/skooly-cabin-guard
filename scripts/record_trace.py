"""Record a trip-end trace on the board (detections + sensor snapshots, never images).

    python3 scripts/record_trace.py --seconds 15 --expected URGENT --name seat3B_person_lamp_on

Writes tests/traces/<name>.json. Commit it: the trace becomes a regression test that
replays the real board run through the engine in CI (tests/test_traces.py).
Uses the same adapters as python/main.py, so stop the App Lab app first (only one
process can own the camera and the Bridge).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import date

import _common  # noqa: F401
from _common import ROOT
from cabinguard.board import make_detector
from cabinguard.config import load_policy, policy_for_model
from cabinguard.hardware.bridge import FLAG_BITS, BridgeHardware


def snapshot_csv(snap) -> str:
    vals, flags, age = [], 0, 0
    for name in ("thermo_c", "humidity", "light_rel", "distance_mm", "movement_g"):
        r = getattr(snap, name)
        vals.append("0" if r.value is None else f"{r.value:.3f}")
        if r.valid:
            flags |= 1 << FLAG_BITS[name]
            age = max(age, r.age_ms)
    return ",".join(vals + [str(flags), str(age)])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seconds", type=float, default=15)
    ap.add_argument("--expected", required=True, choices=["URGENT", "RECHECK", "CLEAR_CANDIDATE", "FAULT"])
    ap.add_argument("--name", required=True, help="letters, digits and _ only; no names of real people")
    ap.add_argument("--notes", default="", help="setup notes: lamp, seat, occluder, camera height")
    args = ap.parse_args()
    if not args.name.replace("_", "").isalnum():
        raise SystemExit("--name: letters, digits and _ only")

    policy = policy_for_model(load_policy(), ROOT / "app.yaml")
    det, hw = make_detector(policy), BridgeHardware()
    det.start()
    t0 = time.monotonic()
    frames, snaps, last_seq = [], [], None
    print(f"recording {args.seconds:.0f} s ... (camera warm-up included)")
    while time.monotonic() - t0 < args.seconds:
        rel = int((time.monotonic() - t0) * 1000)
        f = det.latest_frame()
        if f is not None and f.seq != last_seq:
            last_seq = f.seq
            frames.append({"t_ms": rel, "luma": f.frame_luma, "inference_ms": round(f.inference_ms, 1),
                           "detections": [{"label": d.label, "score": round(d.score, 3),
                                           "box": [round(v, 1) for v in d.box] if d.box else None}
                                          for d in f.detections]})
        if not snaps or rel - snaps[-1]["t_ms"] >= 100:
            snaps.append({"t_ms": rel, "csv": snapshot_csv(hw.read_snapshot())})
        time.sleep(0.02)
    health = det.health()
    det.stop()
    trace = {"name": args.name, "source": f"RECORDED on Arduino UNO Q {date.today().isoformat()}",
             "expected": args.expected, "notes": args.notes, "model_id": health.get("model_id", "?"),
             "frames": frames, "snapshots": snaps}
    out = ROOT / "tests" / "traces" / f"{args.name}.json"
    out.write_text(json.dumps(trace, separators=(",", ":")), encoding="utf-8")
    print(f"{len(frames)} frames, {len(snaps)} snapshots -> {out}")
    if not frames:
        print("WARNING: no frames recorded; check the camera and detector health:", health)
    return 0


if __name__ == "__main__":
    sys.exit(main())
