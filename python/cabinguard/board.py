"""Board adapters chosen from policy.json, shared by python/main.py and scripts/record_trace.py."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .vision.base import PersonDetector


def make_detector(policy: dict[str, Any], app_dir: Path) -> PersonDetector:
    """'eim' = Edge Impulse model with our own camera loop; anything else = App Lab detection brick."""
    if policy.get("detector") == "eim":
        from .vision.eim import EimDetector
        return EimDetector(str(app_dir / "models" / policy.get("eim_model", "model.eim")),
                           camera_index=int(policy.get("camera_index", 2)))
    from .vision.brick import BrickDetector
    return BrickDetector(confidence=float(policy["person_score_uncertain"]))
