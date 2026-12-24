"""Builds the board's camera + AI adapter from policy.json. Used by main.py and record_trace.py."""
from __future__ import annotations

from typing import Any

from .vision.base import PersonDetector
from .vision.brick import BrickDetector


def make_detector(policy: dict[str, Any]) -> PersonDetector:
    return BrickDetector(min_score=float(policy["person_score_uncertain"]),
                         camera_index=int(policy["camera_index"]))
