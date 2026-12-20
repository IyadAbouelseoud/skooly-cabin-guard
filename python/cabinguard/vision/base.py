"""Interface every person detector adapter implements.

The safety engine only sees DetectionFrame objects, so the model can change
(YoloX Nano brick, Edge Impulse int8, Edge Impulse float32) without touching
the policy.
"""
from __future__ import annotations

from typing import Optional, Protocol

from ..contracts import DetectionFrame


class DetectorHealth(dict):
    """Plain dict: ok (bool), model_id (str), detail (str)."""


class PersonDetector(Protocol):
    def start(self) -> None: ...

    def latest_frame(self) -> Optional[DetectionFrame]:
        """Most recent inference result, or None if no frame has arrived yet."""
        ...

    def health(self) -> DetectorHealth: ...

    def stop(self) -> None: ...
