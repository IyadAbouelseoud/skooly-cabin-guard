"""Pack the two apps as zip files that App Lab can import.

    python scripts/make_app_zips.py            # writes dist/*.zip
"""
from __future__ import annotations

import argparse
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APPS = {
    "1-parts-test": (ROOT / "parts-test", ("app.yaml", "python", "sketch")),
    "2-cabinguard": (ROOT, ("app.yaml", "python", "sketch", "assets", "config", "LICENSE.txt")),
}


def pack(out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    made = []
    for name, (base, entries) in APPS.items():
        target = out / f"{name}.zip"
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
            for entry in entries:
                src = base / entry
                files = [src] if src.is_file() else sorted(p for p in src.rglob("*") if p.is_file())
                for f in files:
                    if "__pycache__" not in f.parts:
                        z.write(f, f"{name}/{f.relative_to(base).as_posix()}")
        made.append(target)
    return made


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "dist")
    for path in pack(ap.parse_args().out):
        print(path)
