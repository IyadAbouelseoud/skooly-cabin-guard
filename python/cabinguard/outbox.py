"""Store-and-forward sync of event summaries to a Skooly server.

Events are always saved locally first. When SKOOLY sync is configured and the
server is reachable, unsent summaries are POSTed and marked synced. Nothing in
the safety path waits for this.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import threading
import urllib.error
import urllib.request
from typing import Optional

from .storage import EventStore


class OutboxSync:
    def __init__(self, store: EventStore, url: str, period_s: float = 5.0, timeout_s: float = 2.0) -> None:
        self.store, self.url, self.period_s, self.timeout_s = store, url, period_s, timeout_s
        self.online: Optional[bool] = None
        self.last_error = ""
        self.synced_total = 0
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def sync_once(self) -> int:
        if not self.url:
            self.online = None
            return 0
        batch = self.store.pending()
        if not batch:
            return 0
        body = json.dumps({"source": "skooly-cabinguard", "events": batch}).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        key = os.environ.get("CABINGUARD_SYNC_KEY", "")
        if key:  # shared secret from the environment, never from source or config files
            headers["X-CabinGuard-Signature"] = "sha256=" + hmac.new(key.encode(), body, hashlib.sha256).hexdigest()
        req = urllib.request.Request(self.url, data=body, method="POST", headers=headers)
        ids = [e["id"] for e in batch]
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:  # noqa: S310 (configured URL)
                if 200 <= resp.status < 300:
                    self.store.mark_synced(ids)
                    self.online, self.last_error = True, ""
                    self.synced_total += len(ids)
                    return len(ids)
                self.online, self.last_error = False, f"HTTP {resp.status}"
        except (urllib.error.URLError, OSError, TimeoutError) as exc:
            self.online, self.last_error = False, type(exc).__name__
        self.store.mark_attempt(ids)
        return 0

    def start(self) -> None:
        if self._thread or not self.url:
            return

        def loop() -> None:
            while not self._stop.wait(self.period_s):
                self.sync_once()

        self._thread = threading.Thread(target=loop, name="outbox-sync", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def status(self) -> dict:
        return {"configured": bool(self.url), "online": self.online, "pending": self.store.pending_count(),
                "synced_total": self.synced_total, "last_error": self.last_error}
