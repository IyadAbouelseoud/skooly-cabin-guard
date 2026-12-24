"""The outline view: what the AI is looking at, drawn as lines, so no face is ever on screen."""
from __future__ import annotations

from typing import Iterable, Optional

from ..contracts import Detection

W, H = 640, 480
BACKGROUND = (38, 27, 16)      # BGR, dark navy
LINES = (199, 199, 31)         # Skooly teal
PERSON = (54, 54, 230)
OTHER = (150, 150, 110)       # chairs and other things the AI recognises


def privacy_view(bgr, detections: Iterable[Detection]) -> Optional[bytes]:
    """Shrink, blur and keep only edges. 160x120 is far too small to recognise a face."""
    import cv2
    import numpy as np

    small = cv2.resize(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY), (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    edges = cv2.Canny(cv2.GaussianBlur(small, (3, 3), 0), 40, 110)
    edges = cv2.resize(edges, (W, H), interpolation=cv2.INTER_LINEAR)
    out = np.empty((H, W, 3), np.uint8)
    out[:] = BACKGROUND
    out[edges > 170] = LINES
    for d in detections:
        if d.box is None:
            continue
        x, y, w, h = (int(round(v)) for v in d.box)
        colour, thick = (PERSON, 3) if d.label == "person" else (OTHER, 1)
        cv2.rectangle(out, (x, y), (x + w, y + h), colour, thick)
        cv2.putText(out, f"{d.label} {d.score * 100:.0f}%", (max(4, x + 6), max(22, y + 24)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, colour, 2 if thick > 1 else 1, cv2.LINE_AA)
    ok, jpg = cv2.imencode(".jpg", out, [cv2.IMWRITE_JPEG_QUALITY, 80])
    return jpg.tobytes() if ok else None
