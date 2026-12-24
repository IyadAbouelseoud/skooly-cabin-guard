"""CI gate: keep the PUBLIC repo free of private files, secrets and personal data.

    python scripts/check_repo_hygiene.py          # checks files tracked by git (or all files if no git)
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_DIRS = ("references/", "data/", "datasets/raw/")
FORBIDDEN_SUFFIXES = {".pdf", ".db", ".sqlite", ".env", ".pem", ".key", ".mp4", ".mov", ".avi", ".zip"}
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}
IMAGE_ALLOWED_UNDER = ("media/", "assets/", "docs/")
SECRET_PATTERNS = {
    "AWS key": r"AKIA[0-9A-Z]{16}",
    "GitHub token": r"gh[pousr]_[0-9A-Za-z]{36}",
    "private key": r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "Edge Impulse API key": r"ei_[0-9a-f]{40,}",
    "generic api_key assignment": r"(?i)api[_-]?key\s*[:=]\s*['\"][0-9A-Za-z_\-]{20,}['\"]",
    "Saudi mobile number": r"(?<![\d.])(?:\+?966|0)5\d{8}(?!\d)",
    "email address": r"[A-Za-z0-9._%+-]+@(?!example\.|anthropic\.com|users\.noreply)[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
}
SKIP_CONTENT = {"scripts/check_repo_hygiene.py", "security/board_audit.sh"}


def tracked() -> list[str]:
    try:
        out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout
        return [line for line in out.splitlines() if line]
    except (OSError, subprocess.CalledProcessError):
        return [str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file() and ".git/" not in str(p)]


def main() -> int:
    problems = []
    for rel in tracked():
        p = ROOT / rel
        suffix = p.suffix.lower()
        if rel.startswith(FORBIDDEN_DIRS) and not rel.endswith(".gitkeep"):
            problems.append(f"{rel}: private/runtime folder must not be committed")
        if suffix in FORBIDDEN_SUFFIXES:
            problems.append(f"{rel}: {suffix} files must not be committed (private docs, models, logs or media)")
        if suffix == ".eim" and not rel.startswith("models/"):
            problems.append(f"{rel}: model files go in models/, next to a note on their licence")
        if suffix in IMAGE_SUFFIXES and not rel.startswith(IMAGE_ALLOWED_UNDER):
            problems.append(f"{rel}: images only under media/, assets/ or docs/ (and never of real children)")
        if rel in SKIP_CONTENT or suffix in IMAGE_SUFFIXES or not p.is_file() or p.stat().st_size > 2_000_000:
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for label, pattern in SECRET_PATTERNS.items():
            m = re.search(pattern, text)
            if m:
                problems.append(f"{rel}: possible {label}: {m.group(0)[:12]}...")
    if problems:
        print("Repo hygiene FAILED:")
        print("\n".join(f"  - {x}" for x in problems))
        return 1
    print("Repo hygiene passed: no private files, secrets, personal contacts or stray model files.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
