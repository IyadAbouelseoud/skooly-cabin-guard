"""The camera + AI adapters: every frame gives an answer, and every failure is visible.

The fake `arduino` modules copy the shapes in Arduino's own source (app-bricks-py):
detect() returns confidences as strings from 0 to 100, an empty view returns
{"detection": []}, and a failed inference returns None.
"""
import sys
import types

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("cv2")

from cabinguard.vision.brick import BrickDetector  # noqa: E402
from cabinguard.vision.laptop import decode_yolox, letterbox  # noqa: E402
from cabinguard.vision.view import privacy_view  # noqa: E402


class FakeBoard:
    """What the brick and the camera will do next."""

    def __init__(self):
        self.frame = np.full((480, 640, 3), 128, np.uint8)
        self.answer = {"detection": []}
        self.brick_up = True
        self.camera_up = True


@pytest.fixture
def board(monkeypatch):
    b = FakeBoard()

    class ObjectDetection:
        def __init__(self, confidence=0.3):
            if not b.brick_up:
                raise ValueError("Failed to retrieve model information.")
            self.confidence = confidence

        def detect(self, image_bytes, image_type="jpg", confidence=None):
            assert isinstance(image_bytes, bytes) and image_bytes[:2] == b"\xff\xd8"
            return b.answer

    class Camera:
        def __init__(self, source=0, resolution=(640, 480), fps=10):
            self.source = source

        def start(self):
            if not b.camera_up:
                raise RuntimeError("no camera")

        def capture(self, latest=False):
            return b.frame if b.camera_up else None

        def stop(self):
            pass

    def module(name, **attrs):
        m = types.ModuleType(name)
        m.__dict__.update(attrs)
        monkeypatch.setitem(sys.modules, name, m)

    module("arduino")
    module("arduino.app_bricks")
    module("arduino.app_bricks.object_detection", ObjectDetection=ObjectDetection)
    module("arduino.app_peripherals")
    module("arduino.app_peripherals.camera", Camera=Camera)
    return b


def test_empty_cabin_still_produces_a_new_frame_every_time(board):
    det = BrickDetector()
    det.step()
    first = det.latest_frame()
    det.step()
    second = det.latest_frame()
    assert first.detections == () and second.seq == first.seq + 1
    assert det.health()["ok"]


def test_person_box_and_score_are_converted(board):
    board.answer = {"detection": [{"class_name": "person", "confidence": "87.50",
                                   "bounding_box_xyxy": [100.0, 50.0, 200.0, 250.0]}]}
    det = BrickDetector()
    det.step()
    d = det.latest_frame().detections[0]
    assert (d.label, d.score, d.box) == ("person", 0.875, (100.0, 50.0, 100.0, 200.0))


def test_boxes_are_scaled_when_the_camera_gives_another_size(board):
    board.frame = np.full((960, 1280, 3), 128, np.uint8)
    board.answer = {"detection": [{"class_name": "person", "confidence": "90",
                                   "bounding_box_xyxy": [200, 100, 400, 500]}]}
    det = BrickDetector()
    det.step()
    assert det.latest_frame().detections[0].box == (100.0, 50.0, 100.0, 200.0)


def test_brightness_and_ai_time_are_measured(board):
    board.frame = np.zeros((480, 640, 3), np.uint8)
    det = BrickDetector()
    det.step()
    f = det.latest_frame()
    assert f.frame_luma == 0.0 and f.inference_ms >= 0


def test_failed_inference_is_a_model_fault_and_gives_no_frame(board):
    board.answer = None
    det = BrickDetector()
    det.step()
    assert det.latest_frame() is None
    assert det.health()["model_ok"] is False


def test_unplugged_camera_is_a_camera_fault_then_recovers(board):
    det = BrickDetector()
    det.step()
    seq = det.latest_frame().seq
    board.camera_up = False
    det.step()
    assert det.health()["camera_ok"] is False and det.latest_frame().seq == seq
    board.camera_up = True
    det.step()
    assert det.health()["ok"] and det.latest_frame().seq == seq + 1


def test_brick_not_ready_at_start_is_retried(board):
    board.brick_up = False
    det = BrickDetector()
    det.step()
    assert det.health()["model_ok"] is False
    board.brick_up = True
    det.step()
    assert det.health()["ok"]


def test_privacy_view_is_a_jpeg_that_does_not_contain_the_photo():
    rng = np.random.default_rng(1)
    photo = rng.integers(0, 255, (480, 640, 3), np.uint8)
    jpg = privacy_view(photo, ())
    import cv2
    out = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
    assert out.shape == (480, 640, 3)
    # Only outlines on a flat background: at most a few colours, never the camera's own texture.
    corr = np.corrcoef(cv2.cvtColor(photo, cv2.COLOR_BGR2GRAY).ravel(),
                       cv2.cvtColor(out, cv2.COLOR_BGR2GRAY).ravel())[0, 1]
    assert abs(corr) < 0.2


def test_view_is_only_made_when_someone_is_looking(board):
    det = BrickDetector()
    det.step()
    assert det.view_jpeg() is None  # first ask switches it on
    det.step()
    assert det.view_jpeg()[:2] == b"\xff\xd8"


def test_yolox_decoding_finds_the_right_box_and_drops_duplicates():
    out = np.zeros((1, 3549, 85), np.float32)
    # Grid cell (10, 5) at stride 8: centre (84, 44) after adding the 0.5 offset, size 80x160.
    for i, col in enumerate((10, 11)):
        k = 5 * 52 + col
        out[0, k, :4] = [0.5 - i, 0.5, np.log(10), np.log(20)]  # both cells point at the same centre
        out[0, k, 4] = 0.9 - 0.1 * i
        out[0, k, 5] = 1.0  # class 0 = person
    dets = decode_yolox(out, scale=0.5, min_score=0.3)
    assert len(dets) == 1
    label, score, box = dets[0].label, dets[0].score, dets[0].box
    assert label == "person" and score == pytest.approx(0.9)
    assert box == pytest.approx((88.0, -72.0, 160.0, 320.0), abs=0.01)


def test_letterbox_keeps_shape_and_reports_scale():
    img, scale = letterbox(np.zeros((480, 640, 3), np.uint8), 416)
    assert img.shape == (416, 416, 3) and scale == pytest.approx(0.65)
