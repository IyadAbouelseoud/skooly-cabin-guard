#!/usr/bin/env python3
"""Build the picture set that trains our own AI, from the recipe in this folder.

    python training/make_pictures.py            # about 5 minutes, 400 MB of downloads

It downloads free pictures (Open Images and COCO), blurs every face, makes some harder copies and writes
two folders that Edge Impulse understands: training/out/training and training/out/testing.
The pictures themselves never go into this repo. Only the recipe does: pictures.csv says where each picture
comes from, its licence and who took it; labels.json says where the people, bags and faces are.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import csv
import hashlib
import json
import random
import urllib.request
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
LONG_SIDE = 640


def picture_dice(name: str) -> random.Random:
    """The same picture always gets the same random choices, so everybody builds the same set."""
    return random.Random(int(hashlib.md5(name.encode()).hexdigest(), 16))


def download(row: dict, folder: Path) -> Path:
    path = folder / f"{row['id']}.jpg"
    if not path.exists():
        for attempt in range(3):
            try:
                data = urllib.request.urlopen(row["download"], timeout=30).read()
                break
            except OSError:
                if attempt == 2:
                    raise
        path.write_bytes(data)
    return path


def shrink(img):
    h, w = img.shape[:2]
    scale = LONG_SIDE / max(h, w)
    if scale < 1:
        img = cv2.resize(img, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_AREA)
    return img


def blur_face(img, box) -> None:
    """Replace a face by a smooth blob made of 6x6 colour patches, so nobody can be recognised."""
    h, w = img.shape[:2]
    x0, y0, x1, y1 = box
    pad_x, pad_y = (x1 - x0) * 0.15, (y1 - y0) * 0.15
    x0, y0 = int(max(0, x0 - pad_x)), int(max(0, y0 - pad_y))
    x1, y1 = int(min(w, x1 + pad_x)), int(min(h, y1 + pad_y))
    if x1 - x0 < 4 or y1 - y0 < 4:
        return
    face = img[y0:y1, x0:x1]
    smooth = cv2.resize(cv2.resize(face, (6, 6), interpolation=cv2.INTER_AREA), (x1 - x0, y1 - y0),
                        interpolation=cv2.INTER_CUBIC)
    mask = np.zeros(face.shape[:2], np.uint8)
    half = ((x1 - x0) // 2, (y1 - y0) // 2)
    cv2.ellipse(mask, half, half, 0, 0, 360, 255, -1)
    face[mask > 0] = smooth[mask > 0]


def cover_person(name: str, img, box, seat_pictures: list):
    """Hide 50 to 65% of a person behind a piece of a chair picture. Returns the part you can still see."""
    dice = picture_dice(name)
    x0, y0, x1, y1 = (int(v) for v in box)
    w, h, share = x1 - x0, y1 - y0, dice.uniform(0.5, 0.65)
    side = dice.choice("bblr")  # bottom twice as often: a seat back usually hides the lower body
    if side == "b":
        hide, seen = (x0 - w * 0.1, y0 + h * (1 - share), x1 + w * 0.1, y1), (x0, y0, x1, y0 + h * (1 - share))
    elif side == "l":
        hide, seen = (x0, y0 - h * 0.05, x0 + w * share, y1), (x0 + w * share, y0, x1, y1)
    else:
        hide, seen = (x1 - w * share, y0 - h * 0.05, x1, y1), (x0, y0, x1 - w * share, y1)
    limit = (img.shape[1], img.shape[0]) * 2
    a, b, c, d = (int(max(0, min(v, top))) for v, top in zip(hide, limit, strict=True))
    seat = seat_pictures[dice.randrange(len(seat_pictures))]
    sh, sw = seat.shape[:2]
    left, top = dice.randrange(sw - sw // 2), dice.randrange(sh // 4, sh - sh // 2 + 1)
    patch = seat[top:top + sh // 2, left:left + sw // 2]
    out = img.copy()
    if c - a >= 8 and d - b >= 8:
        out[b:d, a:c] = cv2.resize(patch, (c - a, d - b), interpolation=cv2.INTER_AREA)
    return out, seen


def cover_empty(name: str, img, seat_pictures: list):
    """Paste a piece of a chair on a picture without people, so a pasted piece never means "person"."""
    dice = picture_dice(name + "empty")
    h, w = img.shape[:2]
    cw, ch = round(w * dice.uniform(0.2, 0.5)), round(h * dice.uniform(0.25, 0.6))
    x, y = dice.randrange(w - cw), dice.randrange(h - ch)
    seat = seat_pictures[dice.randrange(len(seat_pictures))]
    sh, sw = seat.shape[:2]
    out = img.copy()
    out[y:y + ch, x:x + cw] = cv2.resize(seat[sh // 4:sh * 3 // 4, sw // 4:sw * 3 // 4], (cw, ch),
                                         interpolation=cv2.INTER_AREA)
    return out


def turn(name: str, img, boxes: dict):
    """Turn the picture on its side: a person who fell over, or a camera that looks from above."""
    h, w = img.shape[:2]
    if picture_dice(name).random() < 0.5:
        return cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE), {
            k: [(h - y1, x0, h - y0, x1) for x0, y0, x1, y1 in v] for k, v in boxes.items()}
    return cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE), {
        k: [(y0, w - x1, y1, w - x0) for x0, y0, x1, y1 in v] for k, v in boxes.items()}


def edge_impulse_boxes(boxes: dict, w: int, h: int) -> list[dict]:
    out = []
    for label, found in boxes.items():
        for x0, y0, x1, y1 in found:
            x0, y0, x1, y1 = max(0, round(x0)), max(0, round(y0)), min(w, round(x1)), min(h, round(y1))
            if x1 - x0 >= 4 and y1 - y0 >= 4:
                out.append({"label": label, "x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0})
    return out


def build_split(folder: Path, rows: list[dict], raw: Path, labels: dict, exam: bool) -> dict:
    """Write one folder of pictures plus its label file. Returns {kind of picture: [names]}."""
    folder.mkdir(exist_ok=True)
    index: dict = {}
    kinds: dict = {}

    def save(name: str, kind: str, img, boxes: dict) -> None:
        h, w = img.shape[:2]
        cv2.imwrite(str(folder / f"{name}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
        index[f"{name}.jpg"] = edge_impulse_boxes(boxes, w, h)
        kinds.setdefault(kind, []).append(name)

    seats, seat_names = [], []
    for row in sorted(rows, key=lambda r: r["kind"] != "empty_seats"):  # seats first: they are the covers
        name, note = row["id"], labels[row["id"]]
        img = shrink(cv2.imread(str(raw / f"{name}.jpg")))
        for face in note["faces"]:
            blur_face(img, face)
        boxes = {"person": note["person"], "bag": note["bag"]}
        save(name, row["kind"], img, boxes)
        if row["kind"] == "empty_seats":
            seats.append(img)
            seat_names.append(name)
        if not note["person"]:
            continue
        # Exam: every person picture also gets both hard copies. Training: some of them.
        dice = picture_dice(name + "use")
        if len(note["person"]) == 1 and (dice.random() < 0.85 or exam):
            hidden, seen = cover_person(name, img, note["person"][0], seats)
            save(f"covered_{name}", "half_hidden", hidden, {"person": [seen]})
        if dice.random() < 0.15 or exam:
            save(f"turned_{name}", "on_its_side", *turn(name, img, boxes))
    for name, img in zip(seat_names, seats, strict=True):
        if exam or picture_dice(name + "use").random() < 0.5:
            save(f"covered_{name}", "covered_seats", cover_empty(name, img, seats), {})
    (folder / "bounding_boxes.labels").write_text(json.dumps(
        {"version": 1, "type": "bounding-box-labels", "boundingBoxes": index}), encoding="utf-8")
    return kinds


def build(out: Path) -> dict:
    rows = list(csv.DictReader((HERE / "pictures.csv").open(encoding="utf-8")))
    labels = json.loads((HERE / "labels.json").read_text(encoding="utf-8"))
    raw = out / "downloads"
    raw.mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(16) as pool:
        list(pool.map(lambda r: download(r, raw), rows))
    summary = {split: build_split(out / split, [r for r in rows if r["set"] == split], raw, labels,
                                  exam=split == "testing") for split in ("testing", "training")}
    (out / "kinds.json").write_text(json.dumps(summary), encoding="utf-8")
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=HERE / "out")
    for name, kinds in build(ap.parse_args().out).items():
        print(name, sum(map(len, kinds.values())), {k: len(v) for k, v in kinds.items()})
