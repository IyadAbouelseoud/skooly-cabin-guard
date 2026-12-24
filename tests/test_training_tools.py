"""The tools that build the training pictures, score the AIs and talk to Edge Impulse (no internet needed)."""
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("cv2")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "training"))

import compare  # noqa: E402
import edge_impulse  # noqa: E402
import make_pictures as mp  # noqa: E402


def noise(h=200, w=300, seed=1):
    return np.random.default_rng(seed).integers(0, 255, (h, w, 3), np.uint8)


def test_boxes_stay_inside_the_picture_and_tiny_ones_are_dropped():
    boxes = {"person": [(-10, 5, 400, 90)], "bag": [(10, 10, 12, 50)]}
    assert mp.edge_impulse_boxes(boxes, 300, 200) == [{"label": "person", "x": 0, "y": 5, "width": 300, "height": 85}]


def test_a_blurred_face_keeps_no_detail_and_the_rest_is_untouched():
    img = noise()
    before = img.copy()
    mp.blur_face(img, (100, 50, 150, 110))
    assert img[70:90, 115:135].std() < before[70:90, 115:135].std() / 3
    assert (img[:40] == before[:40]).all() and (img[:, 170:] == before[:, 170:]).all()


@pytest.mark.parametrize("name", ["a", "b", "c", "d", "e", "f"])
def test_covering_hides_half_or_more_of_the_person(name):
    box = (100, 40, 200, 180)
    out, seen = mp.cover_person(name, noise(), box, [noise(seed=2)])
    share = (seen[2] - seen[0]) * (seen[3] - seen[1]) / (100 * 140)
    assert 0.34 < share < 0.51
    x0, y0, x1, y1 = (int(v) for v in seen)
    assert (out[y0 + 2:y1 - 2, x0 + 2:x1 - 2] == noise()[y0 + 2:y1 - 2, x0 + 2:x1 - 2]).all()


def test_covering_is_the_same_every_time():
    a, b = (mp.cover_person("x", noise(), (100, 40, 200, 180), [noise(seed=2)]) for _ in range(2))
    assert (a[0] == b[0]).all() and a[1] == b[1]


@pytest.mark.parametrize("name", ["a", "b", "c", "d"])
def test_turning_moves_the_box_with_the_person(name):
    img = np.zeros((200, 300, 3), np.uint8)
    img[40:180, 100:150] = 255
    out, boxes = mp.turn(name, img, {"person": [(100, 40, 150, 180)]})
    x0, y0, x1, y1 = boxes["person"][0]
    assert out.shape[:2] == (300, 200)
    assert out[y0:y1, x0:x1].min() == 255 and out.sum() == 255 * 3 * 140 * 50


def test_an_empty_picture_with_a_cover_changes_only_one_piece():
    img = noise()
    out = mp.cover_empty("x", img, [noise(seed=2)])
    changed = (out != img).any(axis=2).mean()
    assert 0.02 < changed < 0.45


def score(normal, hidden, false):
    return {"people found, normal pictures": (normal, 200), "people found, half hidden": (hidden, 90),
            "false alarms, no person there": (false, 200)}


@pytest.mark.parametrize("ours, wins", [
    (score(190, 60, 10), True),
    (score(189, 80, 0), False),   # misses one person more in normal pictures
    (score(200, 80, 11), False),  # one more false alarm
    (score(200, 50, 0), False),   # no better at half-hidden people
])
def test_our_ai_must_win_on_all_three_points(ours, wins):
    assert compare.ours_wins(score(190, 50, 10), ours) is wins


def test_marks_count_people_false_alarms_and_bags():
    kinds = {"lying": ["l"], "sitting": ["s"], "empty_seats": ["e"], "covered_seats": ["c"], "only_bags": ["b"]}
    answers = {"l": [["person", 0.31]], "s": [["person", 0.29]], "e": [["chair", 0.9]], "c": [["person", 0.5]],
               "b": [["suitcase", 0.6], ["person", 0.1]]}
    got = compare.marks(answers, kinds, 0.3, 0.4)
    assert got["people found, normal pictures"] == (1, 2)
    assert got["false alarms, no person there"] == (1, 3)
    assert got["bags found"] == (1, 1)


def test_upload_form_holds_every_file():
    body, kind = edge_impulse.form([("a.jpg", "image/jpeg", b"123"), ("bounding_boxes.labels", "application/json", b"{}")])
    edge = kind.split("boundary=")[1].encode()
    assert body.count(b"--" + edge) == 3 and body.endswith(b"--" + edge + b"--\r\n")
    assert b'filename="a.jpg"' in body and b"123" in body


def test_the_picture_is_sent_whole_in_a_black_square():
    img = np.full((100, 200, 3), (1, 2, 3), np.uint8)  # blue 1, green 2, red 3
    out = edge_impulse.square(img, 320)
    assert out.shape == (320, 320, 3) and (out[:80] == 0).all() and (out[80:240] == (1, 2, 3)).all()
    assert edge_impulse.as_numbers(out)[320 * 160] == 0x030201
