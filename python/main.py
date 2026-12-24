"""CabinGuard on the Arduino UNO Q. App Lab runs this file when you press Run.

Open http://<board address>:8080 for the driver screen, or :8080/setup.html to check
the parts and place the seats.
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = HERE.parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("CABINGUARD_CONFIG_DIR", str(APP / "config"))

from cabinguard.board import make_detector  # noqa: E402
from cabinguard.config import load_policy, load_zones, load_zones_file, policy_for_model  # noqa: E402
from cabinguard.hardware.bridge import BridgeHardware  # noqa: E402
from cabinguard.outbox import OutboxSync  # noqa: E402
from cabinguard.service import CabinGuardService  # noqa: E402
from cabinguard.storage import EventStore  # noqa: E402
from cabinguard.web import serve  # noqa: E402

policy = policy_for_model(load_policy(), APP / "app.yaml")
my_seats = APP / "data" / "zones.json"  # written by the setup page
zones = load_zones_file(my_seats) if my_seats.exists() else load_zones()
store = EventStore(APP / "data" / "events.db")
outbox = OutboxSync(store, policy["sync_url"], float(policy["sync_period_s"]))
service = CabinGuardService(make_detector(policy), BridgeHardware(), zones, policy, store,
                            outbox=outbox, zones_file=my_seats)
service.start()
serve(service, "0.0.0.0", int(policy["dashboard_port"]), block=False)
print(f"CabinGuard is running. Open port {policy['dashboard_port']} on this board's address.", flush=True)

try:
    from arduino.app_utils import App  # type: ignore

    App.run(user_loop=lambda: time.sleep(1))
except ImportError:
    while True:  # running without App Lab
        time.sleep(1)
