"""One loop shared by every camera + AI adapter: grab a frame, run the AI, publish the answer.

Every frame gives an answer, also when the cabin is empty. That is what lets CabinGuard tell
"I looked and saw nobody" apart from "I did not look". Frames stay in memory and are never saved.
"""
from __future__ import annotations

import threading
import time
from typing import Any, Optional

from ..contracts import Detection, DetectionFrame
from .view import privacy_view

FRAME_W, FRAME_H = 640, 480  # must match frame_width / frame_height in config/zones.json
VIEW_KEEPALIVE_S = 3.0       # stop drawing the outline view when nobody has asked for it


class CameraAIDetector:
    """Subclasses provide the four small hooks at the bottom."""

    model_id = "unknown"

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._latest: Optional[DetectionFrame] = None
        self._view: Optional[bytes] = None
        self._view_until = 0.0
        self._seq = 0
        self._model_open = self._camera_open = False
        self._model_ok = self._camera_ok = False
        self._error = "starting"
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    # PersonDetector interface ---------------------------------------------------------
    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, name="cabinguard-camera", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=3)
        if self._camera_open:
            self._close_camera()
            self._camera_open = False

    def latest_frame(self) -> Optional[DetectionFrame]:
        with self._lock:
            return self._latest

    def health(self) -> dict:
        ok = self._camera_ok and self._model_ok
        return {"ok": ok, "camera_ok": self._camera_ok, "model_ok": self._model_ok,
                "model_id": self.model_id, "detail": "ok" if ok else self._error}

    def view_jpeg(self) -> Optional[bytes]:
        """Outline-only picture for the screen. Asking for it keeps it alive for a few seconds."""
        self._view_until = time.monotonic() + VIEW_KEEPALIVE_S
        with self._lock:
            return self._view

    # Loop -----------------------------------------------------------------------------
    def _run(self) -> None:
        while not self._stop.is_set():
            if not self.step():
                self._stop.wait(1.0)  # something is missing; try again in a moment

    def step(self) -> bool:
        """One pass. Returns False when the camera or the AI is not ready."""
        if not self._model_open:
            try:
                self._open_model()
                self._model_open = self._model_ok = True
            except Exception as exc:  # noqa: BLE001 - shown as FAULT, never as clear
                return self._fail("model", exc)
        if not self._camera_open:
            try:
                self._open_camera()
                self._camera_open = True
            except Exception as exc:  # noqa: BLE001
                return self._fail("camera", exc)
        try:
            bgr = self._grab()
        except Exception as exc:  # noqa: BLE001
            bgr, self._error = None, f"{type(exc).__name__}: {exc}"
        if bgr is None:
            self._fail("camera", "no picture from the camera")
            try:
                self._close_camera()  # reopen on the next pass, so plugging it back in just works
            except Exception:  # noqa: BLE001
                pass
            self._camera_open = False
            return False
        captured = int(time.monotonic() * 1000)
        self._camera_ok = True
        t0 = time.perf_counter()
        try:
            found = self._infer(bgr)
        except Exception as exc:  # noqa: BLE001
            return self._fail("model", exc)
        infer_ms = (time.perf_counter() - t0) * 1000.0
        self._model_ok = True
        sx, sy = FRAME_W / bgr.shape[1], FRAME_H / bgr.shape[0]
        dets = tuple(Detection(d.label, d.score, None if d.box is None else
                               (d.box[0] * sx, d.box[1] * sy, d.box[2] * sx, d.box[3] * sy)) for d in found)
        luma = float(bgr.mean()) / 255.0
        view = privacy_view(bgr, dets) if time.monotonic() < self._view_until else None
        with self._lock:
            self._seq += 1
            self._latest = DetectionFrame(self._seq, captured, infer_ms, dets, True, luma, self.model_id)
            self._view = view
        return True

    def _fail(self, part: str, why: Any) -> bool:
        if part == "camera":
            self._camera_ok = False
        else:
            self._model_ok = False
        self._error = f"{part}: {why}"
        with self._lock:
            self._view = None
        return False

    # Hooks ----------------------------------------------------------------------------
    def _open_model(self) -> None:
        raise NotImplementedError

    def _open_camera(self) -> None:
        raise NotImplementedError

    def _close_camera(self) -> None:
        raise NotImplementedError

    def _grab(self):
        """Return the newest frame as a BGR numpy array, or None."""
        raise NotImplementedError

    def _infer(self, bgr) -> list[Detection]:
        """Return every detection with its box in pixels of `bgr`. Raise if the AI gave no answer."""
        raise NotImplementedError
