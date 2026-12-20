"""App Lab entry point for the UNO Q (Linux side).

PROVISIONAL: regenerate app.yaml with App Lab and confirm the App/Bridge imports
on the installed version. The dashboard is served by our own stdlib server on
port 8080 so it does not depend on the WebUI brick API.
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("CABINGUARD_CONFIG_DIR", str(HERE.parent / "config"))

from cabinguard.board import make_detector  # noqa: E402
from cabinguard.config import load_policy, load_zones  # noqa: E402
from cabinguard.hardware.bridge import BridgeHardware  # noqa: E402
from cabinguard.outbox import OutboxSync  # noqa: E402
from cabinguard.service import CabinGuardService  # noqa: E402
from cabinguard.storage import EventStore  # noqa: E402
from cabinguard.web import serve  # noqa: E402


policy = load_policy()
if policy.get("detector") == "mock":
    policy["detector"] = "brick"  # the board never runs the simulator
zones = load_zones()
store = EventStore(HERE.parent / "data" / "events.db")
outbox = OutboxSync(store, policy.get("sync_url", ""), float(policy["sync_period_s"]))
service = CabinGuardService(make_detector(policy, HERE.parent), BridgeHardware(), zones, policy, store, outbox=outbox)
service.start()
serve(service, "0.0.0.0", int(policy.get("dashboard_port", 8080)), block=False)

try:
    from arduino.app_utils import App  # type: ignore

    App.run(user_loop=lambda: time.sleep(1))
except ImportError:
    while True:  # running outside App Lab (for example over SSH)
        time.sleep(1)
