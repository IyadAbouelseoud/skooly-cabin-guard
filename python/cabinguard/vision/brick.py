"""Adapter for App Lab's Video Object Detection brick (built-in YoloX Nano).

PROVISIONAL: method names come from public UNO Q examples
(VideoObjectDetection(confidence, debounce_sec), on_detect_all(callback)).
Confirm them with `arduino-app-cli brick details` and the installed
"Detect Objects on Camera" example before the demo (docs/OPEN_QUESTIONS.md Q1, Q2).

Known gap: if the brick only calls back when something is detected, an empty
cabin produces no frames, and CabinGuard will (correctly) refuse to say clear.
In that case switch policy "detector" to "eim" and use EimDetector, which owns
the camera loop and reports every frame.
"""
from __future__ import annotations

import threading
import time
from typing import Any, Optional

from ..contracts import Detection, DetectionFrame


def _boxes(items: Any) -> list[tuple[float, Optional[tuple[float, float, float, float]]]]:
    """Accept the shapes seen in examples: a list of dicts with 'confidence' and maybe a box."""
    out = []
    for item in items if isinstance(items, list) else [items]:
        if isinstance(item, dict):
            score = float(item.get("confidence", item.get("score", 0.0)))
            box = item.get("bounding_box") or item.get("bbox") or item.get("box")
            if isinstance(box, dict):
                box = (box.get("x", 0), box.get("y", 0), box.get("width", box.get("w", 0)), box.get("height", box.get("h", 0)))
            out.append((score, tuple(float(v) for v in box) if box else None))
        else:
            out.append((float(item), None))
    return out


class BrickDetector:
    def __init__(self, confidence: float = 0.3) -> None:
        self.confidence = confidence
        self._brick = None
        self._lock = threading.Lock()
        self._latest: Optional[DetectionFrame] = None
        self._seq = 0
        self._error = ""
        self.model_id = "app-lab:video_object_detection (YoloX Nano, verify on board)"

    def start(self) -> None:
        try:
            from arduino.app_bricks.video_objectdetection import VideoObjectDetection  # type: ignore
            self._brick = VideoObjectDetection(confidence=self.confidence, debounce_sec=0.0)
            self._brick.on_detect_all(self._on_detect_all)
        except Exception as exc:  # noqa: BLE001 - surfaced as a FAULT, never as clear
            self._error = f"{type(exc).__name__}: {exc}"
            self._brick = None

    def _on_detect_all(self, detections: dict) -> None:
        now = int(time.monotonic() * 1000)
        dets = []
        for label, items in (detections or {}).items():
            for score, box in _boxes(items):
                dets.append(Detection(str(label), score, box))
        with self._lock:
            self._seq += 1
            self._latest = DetectionFrame(seq=self._seq, captured_ms=now, inference_ms=float("nan"),
                                          detections=tuple(dets), model_id=self.model_id)

    def latest_frame(self) -> Optional[DetectionFrame]:
        with self._lock:
            return self._latest

    def health(self) -> dict:
        ok = self._brick is not None
        return {"ok": ok, "camera_ok": ok, "model_ok": ok, "model_id": self.model_id, "detail": self._error or "ok"}

    def stop(self) -> None:
        if self._brick is not None and hasattr(self._brick, "stop"):
            try:
                self._brick.stop()
            except Exception:  # noqa: BLE001
                pass
