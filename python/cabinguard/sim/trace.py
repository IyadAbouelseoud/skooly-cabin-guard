"""Replay a recorded trace (detections + MCU snapshots, never images) through the real engine.

A trace is JSON:
{
  "name": "...", "source": "SYNTHETIC" | "RECORDED on UNO Q <date>", "expected": "URGENT",
  "frames":    [{"t_ms": 0, "luma": 0.6, "inference_ms": 140, "detections": [{"label": "person", "score": 0.8, "box": [x,y,w,h]}]}],
  "snapshots": [{"t_ms": 0, "csv": "27.0,45.0,0.80,1200,0.01,31,40"}]
}
t_ms is relative to the start of the trace. The newest entry at or before "now" is served.
Record traces on the board with scripts/record_trace.py so field runs become regression tests.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from ..clock import Clock
from ..contracts import Detection, DetectionFrame, SensorSnapshot
from ..hardware.bridge import parse_snapshot


def load_trace(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _at(items: list[dict], rel_ms: int) -> Optional[tuple[int, dict]]:
    found = None
    for i, item in enumerate(items):
        if item["t_ms"] <= rel_ms:
            found = (i, item)
        else:
            break
    return found


class TraceDetector:
    def __init__(self, trace: dict, clock: Clock) -> None:
        self.trace, self.clock = trace, clock
        self.model_id = trace.get("model_id", "trace-replay")
        self._t0: Optional[int] = None

    def start(self) -> None:
        self._t0 = self.clock.now_ms()

    def stop(self) -> None:
        self._t0 = None

    def health(self) -> dict:
        ok = self._t0 is not None and bool(self.trace["frames"])
        return {"ok": ok, "camera_ok": ok, "model_ok": True, "model_id": self.model_id, "detail": "trace replay"}

    def latest_frame(self) -> Optional[DetectionFrame]:
        if self._t0 is None:
            return None
        hit = _at(self.trace["frames"], self.clock.now_ms() - self._t0)
        if hit is None:
            return None
        i, f = hit
        dets = tuple(Detection(d["label"], float(d["score"]), tuple(d["box"]) if d.get("box") else None)
                     for d in f.get("detections", []))
        return DetectionFrame(seq=i + 1, captured_ms=self._t0 + f["t_ms"], inference_ms=float(f.get("inference_ms", 0)),
                              detections=dets, frame_luma=f.get("luma"), model_id=self.model_id)


class TraceHardware:
    def __init__(self, trace: dict, clock: Clock) -> None:
        self.trace, self.clock = trace, clock
        self._t0 = clock.now_ms()
        self.alert_pattern = 0

    def read_snapshot(self) -> SensorSnapshot:
        now = self.clock.now_ms()
        hit = _at(self.trace["snapshots"], now - self._t0)
        if hit is None:
            return SensorSnapshot(captured_ms=now, bridge_ok=False, mcu_ok=False)
        return parse_snapshot(hit[1]["csv"], now)

    def set_alert(self, pattern: int) -> bool:
        self.alert_pattern = pattern
        return True

    def heartbeat(self, counter: int) -> bool:
        return True

    def health(self) -> dict:
        return {"ok": True, "detail": "trace replay"}
