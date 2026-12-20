"""Benchmark one or more Edge Impulse .eim models ON THE UNO Q, with the numbers judges ask for.

    python3 scripts/benchmark.py models/person-int8.eim models/person-f32.eim --frames 200
    python3 scripts/benchmark.py models/person-int8.eim --images /home/arduino/bench_images
    python3 scripts/benchmark.py --system-only            # just record board/software versions

For each model it records: file size, SHA-256, input size, warm-up, inference latency
(p50 / p95 / max), throughput, peak RSS memory and SoC temperature before/after.
Frames come from --images (jpg/png) or the live camera (--camera N); they are only
held in memory. Results are appended to results/benchmark.csv and the board facts
to results/system_info.json so every number in the pitch can be traced.

Run this on the board. On a laptop the numbers describe the laptop, not the UNO Q.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import platform
import resource
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def sh(cmd: str) -> str:
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception as exc:  # noqa: BLE001
        return f"unavailable: {exc}"


def soc_temps() -> dict[str, float]:
    out = {}
    for zone in sorted(Path("/sys/class/thermal").glob("thermal_zone*")):
        try:
            out[(zone / "type").read_text().strip()] = int((zone / "temp").read_text()) / 1000.0
        except (OSError, ValueError):
            pass
    return out


def system_info() -> dict:
    pkgs = {}
    for name in ("edge_impulse_linux", "opencv-python-headless", "numpy", "arduino-app-utils"):
        pkgs[name] = sh(f"{sys.executable} -m pip show {name} 2>/dev/null | grep -i ^version") or "not installed"
    return {
        "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "hostname_hash": hashlib.sha256(platform.node().encode()).hexdigest()[:12],  # no raw hostname in a public repo
        "machine": platform.machine(), "kernel": platform.release(), "python": platform.python_version(),
        "os_release": sh("grep PRETTY_NAME /etc/os-release"),
        "cpu": sh("lscpu | grep -E 'Model name|^CPU\\(s\\)|max MHz' | tr -s ' '"),
        "memory": sh("free -m | sed -n 2p"),
        "device_tree_model": sh("cat /proc/device-tree/model 2>/dev/null | tr -d '\\0'"),
        "arduino_app_cli": sh("arduino-app-cli version 2>/dev/null || echo 'record App Lab version from the UI'"),
        "python_packages": pkgs,
        "soc_temps_c": soc_temps(),
    }


def frames(args):
    import cv2  # type: ignore
    if args.images:
        paths = sorted(p for p in Path(args.images).iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
        if not paths:
            raise SystemExit(f"no images in {args.images}")
        i = 0
        while True:
            img = cv2.imread(str(paths[i % len(paths)]))
            i += 1
            yield cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    cap = cv2.VideoCapture(args.camera, cv2.CAP_V4L2)
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    if not cap.isOpened():
        raise SystemExit(f"camera {args.camera} not available; try --camera 0/1/2 or --images")
    try:
        while True:
            ok, bgr = cap.read()
            if ok:
                yield cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    finally:
        cap.release()


def bench(model: Path, args) -> dict:
    from edge_impulse_linux.image import ImageImpulseRunner  # type: ignore
    os.chmod(model, os.stat(model).st_mode | 0o111)
    digest = hashlib.sha256(model.read_bytes()).hexdigest()
    temps_before = soc_temps()
    src = frames(args)
    lat: list[float] = []
    persons = 0
    with ImageImpulseRunner(str(model)) as runner:
        info = runner.init()
        params = info.get("model_parameters", {})
        for _ in range(args.warmup):
            feats, _c = runner.get_features_from_image(next(src))
            runner.classify(feats)
        t_start = time.perf_counter()
        for _ in range(args.frames):
            feats, _c = runner.get_features_from_image(next(src))
            t0 = time.perf_counter()
            res = runner.classify(feats)
            lat.append((time.perf_counter() - t0) * 1000.0)
            persons += sum(1 for b in res.get("result", {}).get("bounding_boxes", []) if b.get("label") == "person")
        wall = time.perf_counter() - t_start
    lat.sort()
    return {
        "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "model_file": model.name, "size_mb": round(model.stat().st_size / 1e6, 2), "sha256_12": digest[:12],
        "project": info.get("project", {}).get("name", "?"),
        "input": f'{params.get("image_input_width", "?")}x{params.get("image_input_height", "?")}',
        "model_type": params.get("model_type", "?"),
        "frames": len(lat), "warmup": args.warmup,
        "p50_ms": round(statistics.median(lat), 1), "p95_ms": round(lat[max(0, int(0.95 * len(lat)) - 1)], 1),
        "max_ms": round(lat[-1], 1), "fps_end_to_end": round(len(lat) / wall, 2),
        "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024, 1),
        "temp_before_c": max(temps_before.values(), default=None), "temp_after_c": max(soc_temps().values(), default=None),
        "person_boxes": persons, "source": "images" if args.images else f"camera {args.camera}",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("models", nargs="*", type=Path)
    ap.add_argument("--frames", type=int, default=200)
    ap.add_argument("--warmup", type=int, default=10)
    ap.add_argument("--images", help="folder of test images (no people's faces needed: use consented or synthetic images)")
    ap.add_argument("--camera", type=int, default=2)
    ap.add_argument("--system-only", action="store_true")
    args = ap.parse_args()
    RESULTS.mkdir(exist_ok=True)
    info = system_info()
    (RESULTS / "system_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(json.dumps(info, indent=2))
    if args.system_only or not args.models:
        return 0
    out = RESULTS / "benchmark.csv"
    for m in args.models:
        row = bench(m, args)
        print(json.dumps(row))
        new = not out.exists()
        with out.open("a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(row))
            if new:
                w.writeheader()
            w.writerow(row)
    print(f"appended to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
