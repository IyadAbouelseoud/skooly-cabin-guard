#!/usr/bin/env python3
"""Talk to our Edge Impulse project, so nobody has to click through the website.

    python training/edge_impulse.py check      # is the key right, and what is in the project?
    python training/edge_impulse.py upload     # send training/out (safe to repeat: copies are skipped)
    python training/edge_impulse.py train                      # train on their computers (about 25 minutes)
    python training/edge_impulse.py build                      # make models/model.eim for the UNO Q
    python training/edge_impulse.py build --target runner-linux-x86_64 --file training/out/laptop.eim
    python training/edge_impulse.py exam --file training/out/laptop.eim     # our AI sits the exam (Linux laptop)

The project key comes from the environment variable EI_API_KEY. Never write it in a file in this repo.
When Claude runs this, the key is added on the way out by the project's network secret, so EI_API_KEY is empty.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import socket
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = "https://studio.edgeimpulse.com/v1/api"
INGESTION = "https://ingestion.edgeimpulse.com/api"


def call(url: str, body: bytes | None = None, headers: dict | None = None, method: str | None = None) -> dict:
    headers = dict(headers or {})
    if os.environ.get("EI_API_KEY"):
        headers["x-api-key"] = os.environ["EI_API_KEY"]
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=120) as r:
            answer = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Edge Impulse said {e.code}: {e.read()[:300].decode(errors='replace')}") from None
    if answer.get("success") is False:
        raise RuntimeError(f"Edge Impulse said: {answer.get('error')}")
    return answer


def studio(path: str, data: dict | None = None) -> dict:
    body = None if data is None else json.dumps(data).encode()
    return call(f"{STUDIO}/{path}", body, {"Content-Type": "application/json"} if data is not None else None)


def project_id() -> int:
    projects = studio("projects")["projects"]
    if len(projects) != 1:
        raise RuntimeError(f"Expected one project for this key, found {len(projects)}")
    return projects[0]["id"]


def form(parts: list[tuple[str, str, bytes]]) -> tuple[bytes, str]:
    """A file upload form. parts: (file name, type, content)."""
    edge = uuid.uuid4().hex
    body = b"".join(
        f'--{edge}\r\nContent-Disposition: form-data; name="data"; filename="{name}"\r\n'
        f"Content-Type: {kind}\r\n\r\n".encode() + content + b"\r\n" for name, kind, content in parts)
    return body + f"--{edge}--\r\n".encode(), f"multipart/form-data; boundary={edge}"


def upload_picture(split: str, path: Path, boxes: list[dict]) -> str:
    labels = json.dumps({"version": 1, "type": "bounding-box-labels", "boundingBoxes": {path.name: boxes}})
    body, kind = form([(path.name, "image/jpeg", path.read_bytes()),
                       ("bounding_boxes.labels", "application/json", labels.encode())])
    answer = call(f"{INGESTION}/{split}/files", body,
                  {"Content-Type": kind, "x-disallow-duplicates": "1", "x-no-label": "1", "x-label": ""})
    result = answer["files"][0]
    if result.get("success"):
        return "sent"
    if "exists" in str(result.get("error", "")).lower() or "duplicate" in str(result.get("error", "")).lower():
        return "already there"
    raise RuntimeError(f"{path.name}: {result.get('error')}")


def upload(out: Path) -> None:
    jobs = []
    for split in ("training", "testing"):
        index = json.loads((out / split / "bounding_boxes.labels").read_text(encoding="utf-8"))["boundingBoxes"]
        jobs += [(split, out / split / name, boxes) for name, boxes in index.items()]
    with cf.ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda job: upload_picture(*job), jobs))
    print({r: results.count(r) for r in sorted(set(results))})


IMAGE_SIZE = 320
IMAGE, FEATURES, LEARN = 1, 2, 3  # the numbers of our three blocks in Edge Impulse
YOLO_PRO = 6493  # Edge Impulse's own number for the YOLO-Pro block


def minutes_left(pid: int) -> float:
    """The free plan gives a project a fixed amount of computing time per month."""
    return studio(str(pid))["computeTime"]["timeLeftMs"] / 60000


def wait_for(pid: int, job: int, name: str) -> None:
    while True:
        status = studio(f"{pid}/jobs/{job}/status")["job"]
        if status.get("finished"):
            break
        time.sleep(15)
    print(f"{name}: {'done' if status.get('finishedSuccessful') else 'FAILED'}, {minutes_left(pid):.1f} minutes left")
    if not status.get("finishedSuccessful"):
        for line in reversed(studio(f"{pid}/jobs/{job}/stdout?limit=40")["stdout"]):
            print(line["data"], end="")
        raise SystemExit(1)


def prepare(pid: int) -> None:
    """The settings a person would click in the website: objects in pictures, UNO Q, 320 x 320, three blocks."""
    studio(str(pid), {"labelingMethod": "object_detection", "latencyDevice": "arduino-unoq"})
    if studio(f"{pid}/impulse").get("impulse"):
        return
    studio(f"{pid}/impulse", {
        "inputBlocks": [{"id": IMAGE, "type": "image", "name": "Image", "title": "Images", "resizeMode": "fit-long",
                         "imageWidth": IMAGE_SIZE, "imageHeight": IMAGE_SIZE}],
        "dspBlocks": [{"id": FEATURES, "type": "image", "name": "Image", "title": "Image", "axes": ["image"],
                       "input": IMAGE, "implementationVersion": 1}],
        "learnBlocks": [{"id": LEARN, "type": "keras-object-detection", "name": "Object detection",
                         "title": "Object Detection (Images)", "dsp": [FEATURES]}]})


def training_settings(epochs: int) -> dict:
    return {
        "mode": "visual", "trainingProcessor": "gpu", "trainingCycles": epochs, "trainTestSplit": 0.1,
        "profileInt8": False,
        "visualLayers": [{"type": "transfer_organization", "organizationModelId": YOLO_PRO}],
        "customParameters": {
            "epochs": str(epochs), "learning-rate": "0.001", "sizing": "nano", "use-pretrained-weights": "true",
            "batch-size": "32", "freeze-backbone": "false", "architecture-type": "attn_silu",
            "spatial-augmentation": "medium", "color-space-augmentation": "low",
            "early-stopping-start-epoch": "15"}}


def train(epochs: int) -> None:
    pid = project_id()
    prepare(pid)
    print(f"{minutes_left(pid):.1f} minutes of computing time left")
    if not studio(f"{pid}/dsp/{FEATURES}")["dsp"]["features"]["generated"]:
        wait_for(pid, studio(f"{pid}/jobs/generate-features", {"dspId": FEATURES, "skipFeatureExplorer": True})["id"],
                 "Preparing the pictures")
    settings = training_settings(epochs)
    studio(f"{pid}/training/keras/{LEARN}", settings)
    wait_for(pid, studio(f"{pid}/jobs/train/keras/{LEARN}", settings)["id"], "Training")


def build(target: str, file: Path) -> None:
    pid = project_id()
    # Let the AI report weak signs too (from 10% sure). Our own app decides what counts, in config/policy.json.
    studio(f"{pid}/impulse/1/set-thresholds", {"allowCreatingRegenerateModelTestingJobs": False,
           "thresholds": [{"blockId": LEARN, "key": "min_score", "value": 0.1}]})
    job = studio(f"{pid}/jobs/build-ondevice-model?type={target}", {"engine": "tflite", "modelType": "float32"})["id"]
    wait_for(pid, job, "Building")
    request = urllib.request.Request(
        f"{STUDIO}/{pid}/deployment/download?type={target}&engine=tflite&modelType=float32",
        headers={"x-api-key": os.environ["EI_API_KEY"]} if os.environ.get("EI_API_KEY") else {})
    with urllib.request.urlopen(request, timeout=120) as r:
        file.write_bytes(r.read())
    file.chmod(0o755)
    print(f"Saved {file} ({file.stat().st_size / 1e6:.1f} MB)")


class Runner:
    """Talks to a .eim file, the small program Edge Impulse makes from our AI."""

    def __init__(self, file: Path):
        address = str(Path(tempfile.mkdtemp()) / "ai.sock")
        self.program = subprocess.Popen([str(file.resolve()), address], stdout=subprocess.DEVNULL)
        self.line = socket.socket(socket.AF_UNIX)
        for _ in range(50):
            try:
                self.line.connect(address)
                break
            except OSError:
                time.sleep(0.1)
        self.count = 0
        self.about = self.ask({"hello": 1})["model_parameters"]

    def ask(self, message: dict) -> dict:
        self.count += 1
        self.line.sendall(json.dumps({**message, "id": self.count}).encode() + b"\0")
        answer = b""
        while not answer.rstrip(b"\n").endswith(b"\0"):
            piece = self.line.recv(1 << 16)
            if not piece:
                raise RuntimeError("The AI program stopped")
            answer += piece
        answer = json.loads(answer.rstrip(b"\0\n"))
        if not answer.get("success"):
            raise RuntimeError(answer.get("error"))
        return answer

    def close(self) -> None:
        self.line.close()
        self.program.terminate()


def exam(file: Path, out: Path) -> None:
    import cv2
    ai = Runner(file)
    answers, times = {}, []
    size = ai.about["image_input_width"]
    for path in sorted((out / "testing").glob("*.jpg")):
        reply = ai.ask({"classify": as_numbers(square(cv2.imread(str(path)), size))})
        answers[path.stem] = [[b["label"], round(b["value"], 3)] for b in reply["result"].get("bounding_boxes", [])]
        times.append(reply["timing"]["classification"])
    ai.close()
    (out / "our_ai.json").write_text(json.dumps(answers), encoding="utf-8")
    print(f"{len(answers)} pictures, {sum(times) / len(times):.0f} ms each on this computer. "
          f"Now run: python training/compare.py --answers {out / 'our_ai.json'}")


def square(img, size: int):
    """The whole picture in a black square, the way Edge Impulse prepares it ("fit longest axis")."""
    import cv2
    import numpy as np
    h, w = img.shape[:2]
    scale = size / max(h, w)
    small = cv2.resize(img, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_AREA)
    out = np.zeros((size, size, 3), np.uint8)
    y, x = (size - small.shape[0]) // 2, (size - small.shape[1]) // 2
    out[y:y + small.shape[0], x:x + small.shape[1]] = small
    return out


def as_numbers(img) -> list[int]:
    """One number per pixel, 0xRRGGBB, as the .eim program wants it."""
    b, g, r = (img[:, :, i].astype(int) for i in range(3))
    return ((r << 16) + (g << 8) + b).ravel().tolist()


def check() -> None:
    pid = project_id()
    info = studio(str(pid))
    print("Project:", info["project"]["name"], pid)
    print("Pictures:", info.get("dataSummaryPerCategory"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("check", "upload", "train", "build", "exam"))
    ap.add_argument("--out", type=Path, default=HERE / "out")
    ap.add_argument("--epochs", type=int, default=20, help="how many times it sees all pictures")
    ap.add_argument("--target", default="runner-linux-aarch64", help="which computer the AI is built for")
    ap.add_argument("--file", type=Path, default=HERE.parent / "models" / "model.eim")
    args = ap.parse_args()
    {"check": check, "upload": lambda: upload(args.out), "train": lambda: train(args.epochs),
     "build": lambda: build(args.target, args.file), "exam": lambda: exam(args.file, args.out)}[args.what]()
