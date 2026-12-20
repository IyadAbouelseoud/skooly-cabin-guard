"""Edge Impulse .eim detector with our own camera loop (full control of every frame).

Uses the documented Edge Impulse Linux Python SDK (edge_impulse_linux.image.ImageImpulseRunner)
and OpenCV. Each processed frame, empty or not, becomes a DetectionFrame with its
capture time, inference time and mean brightness, so stale or dark views are visible.

Install on the board (with internet, before going offline):
    pip install --no-cache-dir edge_impulse_linux opencv-python-headless
Deploy from Edge Impulse Studio for "Arduino UNO Q" (CPU, int8 or float32) or the
UNO Q GPU target, copy the .eim into models/, and `chmod +x` it.
Frames are processed in memory and never written to disk.
"""
from __future__ import annotations

import threading
import time
from typing import Optional

from ..contracts import Detection, DetectionFrame


class EimDetector:
    def __init__(self, model_path: str, camera_index: int = 2, width: int = 640, height: int = 480) -> None:
        self.model_path, self.camera_index, self.width, self.height = model_path, camera_index, width, height
        self.model_id = f"edge-impulse:{model_path.rsplit('/', 1)[-1]}"
        self._lock = threading.Lock()
        self._latest: Optional[DetectionFrame] = None
        self._seq = 0
        self._camera_ok = False
        self._model_ok = False
        self._error = ""
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._loop, name="eim-detector", daemon=True)
        self._thread.start()

    def _loop(self) -> None:
        try:
            import cv2  # type: ignore
            from edge_impulse_linux.image import ImageImpulseRunner  # type: ignore
        except Exception as exc:  # noqa: BLE001
            self._error = f"missing dependency: {exc}"
            return
        cap = cv2.VideoCapture(self.camera_index, cv2.CAP_V4L2)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self._camera_ok = cap.isOpened()
        try:
            with ImageImpulseRunner(self.model_path) as runner:
                info = runner.init()
                self.model_id = f"edge-impulse:{info.get('project', {}).get('name', '?')}:{self.model_path.rsplit('/', 1)[-1]}"
                self._model_ok = True
                while not self._stop.is_set():
                    ok, bgr = cap.read()
                    captured = int(time.monotonic() * 1000)
                    if not ok:
                        self._camera_ok = False
                        time.sleep(0.2)
                        continue
                    self._camera_ok = True
                    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                    luma = float(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).mean() / 255.0)
                    features, cropped = runner.get_features_from_image(rgb)
                    t0 = time.perf_counter()
                    res = runner.classify(features)
                    infer_ms = (time.perf_counter() - t0) * 1000.0
                    sx = bgr.shape[1] / cropped.shape[1]
                    sy = bgr.shape[0] / cropped.shape[0]
                    dets = tuple(
                        Detection(b["label"], float(b["value"]),
                                  (b["x"] * sx, b["y"] * sy, b["width"] * sx, b["height"] * sy))
                        for b in res.get("result", {}).get("bounding_boxes", [])
                    )
                    with self._lock:
                        self._seq += 1
                        self._latest = DetectionFrame(self._seq, captured, infer_ms, dets, True, luma, self.model_id)
                    del rgb, bgr, features, cropped  # frames live only in memory
        except Exception as exc:  # noqa: BLE001
            self._model_ok = False
            self._error = f"{type(exc).__name__}: {exc}"
        finally:
            cap.release()

    def latest_frame(self) -> Optional[DetectionFrame]:
        with self._lock:
            return self._latest

    def health(self) -> dict:
        return {"ok": self._camera_ok and self._model_ok, "camera_ok": self._camera_ok,
                "model_ok": self._model_ok, "model_id": self.model_id, "detail": self._error or "ok"}

    def stop(self) -> None:
        self._stop.set()
