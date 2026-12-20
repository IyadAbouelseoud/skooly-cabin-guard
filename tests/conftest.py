import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402

from cabinguard.config import load_policy, load_zones  # noqa: E402


@pytest.fixture
def policy():
    return load_policy()


@pytest.fixture
def zones():
    return load_zones()
