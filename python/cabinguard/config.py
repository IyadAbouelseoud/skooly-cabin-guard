"""Loads the single versioned policy file and the seat-zone map.

All thresholds live in config/policy.json. Nothing else in the code may hardcode
a safety threshold.
"""
from __future__ import annotations

import json
import math
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_HERE = Path(__file__).resolve()


def _default_config_dir() -> Path:
    env = os.environ.get("CABINGUARD_CONFIG_DIR")
    if env:
        return Path(env)
    # Repo layout: <repo>/python/cabinguard/config.py -> <repo>/config
    for parent in _HERE.parents:
        candidate = parent / "config"
        if (candidate / "policy.json").exists():
            return candidate
    raise FileNotFoundError("config/policy.json not found; set CABINGUARD_CONFIG_DIR")


@dataclass(frozen=True)
class Zone:
    id: str
    row: int
    side: str
    rect: tuple[float, float, float, float]  # x, y, w, h
    visible: bool

    def contains(self, x: float, y: float) -> bool:
        rx, ry, rw, rh = self.rect
        return rx <= x < rx + rw and ry <= y < ry + rh


@dataclass(frozen=True)
class ZoneMap:
    frame_width: int
    frame_height: int
    zones: tuple[Zone, ...]
    camera: dict

    def zone_for_box(self, box: tuple[float, float, float, float] | None) -> str:
        """Map a detection box to a zone by its centre. Unknown boxes go to 'UNMAPPED'."""
        if box is None:
            return "UNMAPPED"
        x, y, w, h = box
        cx, cy = x + w / 2.0, y + h / 2.0
        # Seats first, the aisle last, so a seat wins over the aisle strip.
        for zone in sorted(self.zones, key=lambda z: z.id == "AISLE"):
            if zone.contains(cx, cy):
                return zone.id
        return "UNMAPPED"

    def with_visibility(self, overrides: dict[str, bool]) -> "ZoneMap":
        zones = tuple(
            Zone(z.id, z.row, z.side, z.rect, overrides.get(z.id, z.visible)) for z in self.zones
        )
        return ZoneMap(self.frame_width, self.frame_height, zones, self.camera)

    def with_rects(self, rects: Any) -> "ZoneMap":
        """New seat boxes from the setup page. Raises ValueError on anything that is not a box in the picture."""
        if not isinstance(rects, dict):
            raise ValueError("expected {seat: [x, y, w, h]}")
        unknown = set(rects) - {z.id for z in self.zones}
        if unknown:
            raise ValueError(f"unknown seat {sorted(unknown)[0]}")
        clean = {}
        for zid, r in rects.items():
            if not isinstance(r, list) or len(r) != 4 or not all(
                    isinstance(v, (int, float)) and math.isfinite(v) for v in r):
                raise ValueError(f"{zid}: need four numbers")
            x, y, w, h = (float(v) for v in r)
            if x < 0 or y < 0 or w < 10 or h < 10 or x + w > self.frame_width or y + h > self.frame_height:
                raise ValueError(f"{zid}: the box must be inside the picture")
            clean[zid] = (x, y, w, h)
        zones = tuple(Zone(z.id, z.row, z.side, clean.get(z.id, z.rect), z.visible) for z in self.zones)
        return ZoneMap(self.frame_width, self.frame_height, zones, self.camera)

    def as_dict(self) -> dict:
        return {
            "frame_width": self.frame_width,
            "frame_height": self.frame_height,
            "camera": self.camera,
            "zones": [
                {"id": z.id, "row": z.row, "side": z.side, "rect": list(z.rect), "visible": z.visible}
                for z in self.zones
            ],
        }


def load_policy(config_dir: Path | None = None) -> dict[str, Any]:
    path = (config_dir or _default_config_dir()) / "policy.json"
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return {k: v for k, v in data.items() if not k.startswith("_")}


def policy_for_model(policy: dict[str, Any], app_yaml: Path) -> dict[str, Any]:
    """Our own AI is sure in a different way than the ready one, so it has its own score limits.

    App Lab writes the chosen model into app.yaml. Models from Edge Impulse are called ei-model-...
    """
    try:
        ours = re.search(r"model:\s*[\"']?ei-model-", app_yaml.read_text(encoding="utf-8"))
    except OSError:
        ours = None
    return {**policy, **policy["own_ai"]} if ours else policy


def load_zones(config_dir: Path | None = None) -> ZoneMap:
    return load_zones_file((config_dir or _default_config_dir()) / "zones.json")


def load_zones_file(path: Path) -> ZoneMap:
    with open(path, encoding="utf-8") as fh:
        return zones_from_dict(json.load(fh))


def zones_from_dict(data: dict) -> ZoneMap:
    zones = tuple(
        Zone(
            id=str(z["id"]),
            row=int(z.get("row", 0)),
            side=str(z.get("side", "-")),
            rect=tuple(float(v) for v in z["rect"]),  # type: ignore[arg-type]
            visible=bool(z.get("visible", True)),
        )
        for z in data["zones"]
    )
    ids = [z.id for z in zones]
    if len(ids) != len(set(ids)):
        raise ValueError("zone ids must be unique")
    return ZoneMap(int(data["frame_width"]), int(data["frame_height"]), zones, dict(data.get("camera", {})))
