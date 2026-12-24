"""The board's eyes: App Lab's "Object Detection" brick plus our own USB camera loop.

We use the image brick (arduino:object_detection), not the video brick. The video brick only
calls back when it finds something, so an empty bus would look the same as a broken camera.
With the image brick we send each frame and always get an answer back, even "nothing here".

The model is the one App Lab ships (YoloX Nano, 80 everyday objects including person and
backpack). To use your own Edge Impulse model, choose it for this brick in App Lab. This file
does not change; main.py picks the score limits that belong to it.
"""
from __future__ import annotations

from ..contracts import Detection
from .camera_ai import FRAME_H, FRAME_W, CameraAIDetector


class BrickDetector(CameraAIDetector):
    def __init__(self, min_score: float = 0.3, camera_index: int = 0) -> None:
        super().__init__()
        self.min_score, self.camera_index = min_score, camera_index
        self.model_id = "App Lab object_detection brick"
        self._brick = self._camera = None

    def _open_model(self) -> None:
        from arduino.app_bricks.object_detection import ObjectDetection  # type: ignore
        self._brick = ObjectDetection(confidence=self.min_score)

    def _open_camera(self) -> None:
        from arduino.app_peripherals.camera import Camera  # type: ignore
        self._camera = Camera(self.camera_index, resolution=(FRAME_W, FRAME_H), fps=10)
        self._camera.start()

    def _close_camera(self) -> None:
        self._camera.stop()

    def _grab(self):
        return self._camera.capture(latest=True)

    def _infer(self, bgr) -> list[Detection]:
        import cv2
        ok, jpg = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, 85])
        answer = self._brick.detect(jpg.tobytes(), image_type="jpg") if ok else None
        if answer is None:
            raise RuntimeError("the AI brick gave no answer")
        out = []
        for d in answer["detection"]:
            x1, y1, x2, y2 = (float(v) for v in d["bounding_box_xyxy"])
            out.append(Detection(d["class_name"], float(d["confidence"]) / 100.0, (x1, y1, x2 - x1, y2 - y1)))
        return out
