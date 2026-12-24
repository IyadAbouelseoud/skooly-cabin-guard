"""The laptop's eyes, for rehearsing at home: webcam plus the same kind of AI model as the board.

YoloX Nano (Apache-2.0, Megvii) run with onnxruntime. rehearsal/run.py downloads the model file.
Speed and accuracy measured here describe the laptop, not the Arduino.
"""
from __future__ import annotations

from pathlib import Path

from ..contracts import Detection
from .camera_ai import FRAME_H, FRAME_W, CameraAIDetector

INPUT = 416
COCO = tuple(name.replace("_", " ") for name in (
    "person bicycle car motorcycle airplane bus train truck boat traffic_light fire_hydrant stop_sign "
    "parking_meter bench bird cat dog horse sheep cow elephant bear zebra giraffe backpack umbrella handbag tie "
    "suitcase frisbee skis snowboard sports_ball kite baseball_bat baseball_glove skateboard surfboard "
    "tennis_racket bottle wine_glass cup fork knife spoon bowl banana apple sandwich orange broccoli carrot "
    "hot_dog pizza donut cake chair couch potted_plant bed dining_table toilet tv laptop mouse remote keyboard "
    "cell_phone microwave oven toaster sink refrigerator book clock vase scissors teddy_bear hair_drier "
    "toothbrush").split())
assert len(COCO) == 80


def letterbox(bgr, size: int = INPUT):
    import cv2
    import numpy as np
    scale = min(size / bgr.shape[0], size / bgr.shape[1])
    h, w = int(bgr.shape[0] * scale), int(bgr.shape[1] * scale)
    out = np.full((size, size, 3), 114, np.uint8)
    out[:h, :w] = cv2.resize(bgr, (w, h), interpolation=cv2.INTER_LINEAR)
    return out, scale


def decode_yolox(output, scale: float, min_score: float, iou_limit: float = 0.45) -> list[Detection]:
    """Turn the raw network output into boxes, keeping one box per object."""
    import numpy as np
    grids, strides = [], []
    for stride in (8, 16, 32):
        n = INPUT // stride
        yy, xx = np.mgrid[0:n, 0:n]
        grids.append(np.stack([xx.ravel(), yy.ravel()], 1))
        strides.append(np.full((n * n, 1), stride))
    grid, stride = np.concatenate(grids), np.concatenate(strides)
    p = output[0]
    scores = p[:, 4:5] * p[:, 5:]
    cls = scores.argmax(1)
    best = scores[np.arange(len(p)), cls]
    keep = best >= min_score
    p, cls, best, grid, stride = p[keep], cls[keep], best[keep], grid[keep], stride[keep]
    centre, size = (p[:, :2] + grid) * stride / scale, np.exp(p[:, 2:4]) * stride / scale
    x1y1, x2y2 = centre - size / 2, centre + size / 2
    out: list[Detection] = []
    order = list(best.argsort()[::-1])
    while order:
        i = order.pop(0)
        out.append(Detection(COCO[cls[i]], float(best[i]),
                             tuple(float(v) for v in (*x1y1[i], *size[i]))))
        rest = []
        for j in order:
            inter = np.clip(np.minimum(x2y2[i], x2y2[j]) - np.maximum(x1y1[i], x1y1[j]), 0, None).prod()
            iou = inter / (size[i].prod() + size[j].prod() - inter)
            if cls[i] != cls[j] or iou < iou_limit:
                rest.append(j)
        order = rest
    return out


class LaptopDetector(CameraAIDetector):
    """source: webcam number, or the path of a video or picture (played in a loop)."""

    def __init__(self, model_path: str, source: int | str = 0, min_score: float = 0.3) -> None:
        super().__init__()
        self.model_path, self.source, self.min_score = model_path, source, min_score
        self.model_id = "YoloX Nano on this laptop"
        self._session = self._cap = self._still = None

    def _open_model(self) -> None:
        import onnxruntime
        self._session = onnxruntime.InferenceSession(self.model_path, providers=["CPUExecutionProvider"])

    def _open_camera(self) -> None:
        import cv2
        if isinstance(self.source, str) and Path(self.source).suffix.lower() in (".jpg", ".jpeg", ".png"):
            self._still = cv2.imread(self.source)
            if self._still is None:
                raise RuntimeError(f"cannot read {self.source}")
            return
        self._cap = cv2.VideoCapture(self.source)
        if not self._cap.isOpened():
            raise RuntimeError(f"cannot open camera or video {self.source}")
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_W)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_H)
        self._cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    def _close_camera(self) -> None:
        if self._cap is not None:
            self._cap.release()

    def _grab(self):
        if self._still is not None:
            self._stop.wait(0.1)
            return self._still
        ok, bgr = self._cap.read()
        if not ok and isinstance(self.source, str):  # end of the video: start again
            import cv2
            self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, bgr = self._cap.read()
        return bgr if ok else None

    def _infer(self, bgr) -> list[Detection]:
        import numpy as np
        img, scale = letterbox(bgr)
        blob = img.transpose(2, 0, 1)[None].astype(np.float32)
        return decode_yolox(self._session.run(None, {self._session.get_inputs()[0].name: blob})[0], scale, self.min_score)
