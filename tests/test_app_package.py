"""What App Lab gets must be complete and in Arduino's format."""
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from make_app_zips import pack  # noqa: E402


def test_zips_have_one_root_folder_and_the_required_files(tmp_path):
    for path in pack(tmp_path):
        names = zipfile.ZipFile(path).namelist()
        root = path.stem
        assert {n.split("/")[0] for n in names} == {root}
        assert re.fullmatch(r"[A-Za-z0-9_\- ]+", root)  # App Lab's rule for folder names
        for need in ("app.yaml", "python/main.py", "sketch/sketch.ino", "sketch/sketch.yaml"):
            assert f"{root}/{need}" in names
        assert not [n for n in names if n.endswith((".db", ".onnx", ".pyc"))]


def test_both_apps_use_the_same_sketch():
    for name in ("sketch.ino", "sketch.yaml"):
        assert (ROOT / "sketch" / name).read_bytes() == (ROOT / "parts-test" / "sketch" / name).read_bytes()


def test_sketch_yaml_pins_every_library_version():
    """App Lab answers "Library not found" when a version is missing."""
    lines = re.findall(r"^\s+- (?:dependency: )?([A-Z].*)$", (ROOT / "sketch" / "sketch.yaml").read_text(), re.M)
    assert lines and all(re.search(r"\(\d+\.\d+\.\d+\)$", line) for line in lines)


def test_main_starts_from_the_zip_without_arduino_and_reports_faults(tmp_path):
    """On a computer with no Arduino libraries the app must start and say what is missing."""
    import json
    import time
    import urllib.request
    zipfile.ZipFile(pack(tmp_path)[1]).extractall(tmp_path)
    app = tmp_path / "2-cabinguard"
    policy = json.loads((app / "config" / "policy.json").read_text())
    policy["dashboard_port"] = 18123
    (app / "config" / "policy.json").write_text(json.dumps(policy))
    proc = subprocess.Popen([sys.executable, "python/main.py"], cwd=app)
    try:
        for _ in range(50):
            try:
                with urllib.request.urlopen("http://127.0.0.1:18123/api/setup", timeout=1) as r:
                    parts = json.load(r)["parts"]
                break
            except OSError:
                time.sleep(0.1)
        assert parts["camera"] is False and parts["ai_model"] is False and parts["thermo"] is None
    finally:
        proc.terminate()
        proc.wait(5)
