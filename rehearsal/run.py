"""Rehearse the whole demo on a laptop: real webcam, real AI, pretend sensors. No Arduino needed.

    python rehearsal/run.py                  # uses the webcam
    python rehearsal/run.py --camera 1       # another camera
    python rehearsal/run.py --file bus.mp4   # a video or a picture instead

On Windows, double-click rehearsal/START_WINDOWS.bat instead.
The driver screen opens at http://127.0.0.1:8000 and says "PRACTICE" because the sensors are
pretend. Speed and accuracy on a laptop say nothing about the Arduino.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
import threading
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from cabinguard.clock import Clock  # noqa: E402
from cabinguard.config import load_policy, load_zones, load_zones_file  # noqa: E402
from cabinguard.service import CabinGuardService  # noqa: E402
from cabinguard.sim.mocks import MockHardware, ScenarioHolder  # noqa: E402
from cabinguard.storage import EventStore  # noqa: E402
from cabinguard.vision.laptop import LaptopDetector  # noqa: E402
from cabinguard.web import serve  # noqa: E402

MODEL_URL = "https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_nano.onnx"
MODEL_SHA256 = "c789161ed43c8269fcd4e67c67eeeb4e80c622da2eb296a20bc6007bd18a0b7d"
MODEL = ROOT / "data" / "yolox_nano.onnx"


def get_model() -> Path:
    if not MODEL.exists():
        print("Downloading the AI model (4 MB, one time only) ...")
        MODEL.parent.mkdir(exist_ok=True)
        with urllib.request.urlopen(MODEL_URL, timeout=60) as r:
            data = r.read()
        if hashlib.sha256(data).hexdigest() != MODEL_SHA256:
            raise SystemExit("The model download is damaged. Please run this again.")
        MODEL.write_bytes(data)
    return MODEL


def build(source: int | str, db: Path | str, zones_file: Path) -> CabinGuardService:
    policy, clock = load_policy(), Clock()
    zones = load_zones_file(zones_file) if zones_file.exists() else load_zones()
    return CabinGuardService(
        LaptopDetector(str(get_model()), source, float(policy["person_score_uncertain"])),
        MockHardware(ScenarioHolder("empty"), clock), zones, policy, EventStore(db), clock=clock,
        simulated=True, zones_file=zones_file)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--file", help="video or picture to use instead of the webcam")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    service = build(args.file or args.camera, ROOT / "data" / "rehearsal.db", ROOT / "data" / "rehearsal_zones.json")
    service.start()
    url = f"http://127.0.0.1:{args.port}"
    print(f"Ready: {url}   (press Ctrl+C here to stop)")
    if not args.no_browser:
        threading.Timer(1.0, webbrowser.open, [url]).start()
    try:
        serve(service, "127.0.0.1", args.port)
    except KeyboardInterrupt:
        service.stop()


if __name__ == "__main__":
    main()
