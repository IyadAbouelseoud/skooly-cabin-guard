"""Take training photos for an optional custom Edge Impulse model (Route B in the guide).

    pip install opencv-python
    python scripts/capture_images.py                  # laptop webcam (camera 0)
    python scripts/capture_images.py --camera 1 --session chairs_lamp_off

A preview window opens. Press SPACE to save a photo, A to toggle auto-capture
(one photo every --every seconds), Q to quit. Photos go to datasets/raw/<session>/,
which is never committed (.gitignore and the CI hygiene check block it).
Upload that folder in Edge Impulse Studio under Data acquisition.

This is a training-data tool used only with consenting adults and dolls or plush toys.
The CabinGuard app itself never saves frames.
"""
from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--session", default=datetime.now().strftime("session_%Y%m%d_%H%M"),
                    help="folder name: describe the setup, never a person's name")
    ap.add_argument("--every", type=float, default=2.0, help="seconds between auto-capture photos")
    ap.add_argument("--width", type=int, default=640)
    ap.add_argument("--height", type=int, default=480)
    args = ap.parse_args()
    if not args.session.replace("_", "").replace("-", "").isalnum():
        raise SystemExit("--session: letters, digits, - and _ only")
    try:
        import cv2  # type: ignore
    except ImportError:
        raise SystemExit("OpenCV missing: pip install opencv-python") from None

    out = ROOT / "datasets" / "raw" / args.session
    out.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(args.camera)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)
    if not cap.isOpened():
        raise SystemExit(f"camera {args.camera} not found; try --camera 1")

    saved, auto, last = 0, False, 0.0
    print(f"Saving to {out}. SPACE = photo, A = auto on/off, Q = quit.")
    while True:
        ok, frame = cap.read()
        if not ok:
            continue
        now = time.monotonic()
        take = auto and now - last >= args.every
        view = frame.copy()
        cv2.putText(view, f"{saved} saved  auto={'ON' if auto else 'off'}  SPACE/A/Q", (10, 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        cv2.imshow("CabinGuard capture", view)
        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), 27):
            break
        if key in (ord("a"), ord("A")):
            auto = not auto
        if key == ord(" ") or take:
            path = out / f"{args.session}_{saved:04d}.jpg"
            cv2.imwrite(str(path), frame)
            saved, last = saved + 1, now
    cap.release()
    cv2.destroyAllWindows()
    print(f"{saved} photos in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
