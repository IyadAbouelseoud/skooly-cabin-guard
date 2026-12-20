import json
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from cabinguard.outbox import OutboxSync
from cabinguard.storage import EventStore


def fill(store, n=5):
    for i in range(n):
        store.append("DEMO-001", f"E{i}", "RECHECK", ["LOW_LIGHT"], {"i": i}, "t", i)


def test_chain_verifies(tmp_path):
    s = EventStore(tmp_path / "e.db")
    fill(s)
    assert s.verify_chain() == (True, None, 5)


def test_tampering_is_detected(tmp_path):
    path = tmp_path / "e.db"
    s = EventStore(path)
    fill(s)
    s.close()
    con = sqlite3.connect(path)
    con.execute("UPDATE events SET state='CLEAR_CANDIDATE' WHERE id=3")
    con.commit()
    con.close()
    ok, bad, n = EventStore(path).verify_chain()
    assert not ok and bad == 3 and n == 5


def test_deleting_an_event_is_detected(tmp_path):
    path = tmp_path / "e.db"
    s = EventStore(path)
    fill(s)
    s.close()
    con = sqlite3.connect(path)
    con.execute("DELETE FROM events WHERE id=2")
    con.commit()
    con.close()
    ok, bad, _ = EventStore(path).verify_chain()
    assert not ok and bad == 3


def test_outbox_pending_and_unsynced_events(tmp_path):
    s = EventStore(tmp_path / "e.db")
    s.append("T", "LOCAL_ONLY", "IDLE", [], {}, "t", 0, sync=False)
    fill(s, 3)
    assert s.pending_count() == 3


class _Sink(BaseHTTPRequestHandler):
    received: list = []

    def do_POST(self):  # noqa: N802
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        _Sink.received.append(body)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"{}")

    def log_message(self, *a):
        pass


def test_outbox_delivers_and_survives_offline(tmp_path):
    s = EventStore(tmp_path / "e.db")
    fill(s, 3)
    dead = OutboxSync(s, "http://127.0.0.1:9/none", timeout_s=0.3)
    assert dead.sync_once() == 0 and s.pending_count() == 3  # offline: nothing lost

    srv = HTTPServer(("127.0.0.1", 0), _Sink)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        live = OutboxSync(s, f"http://127.0.0.1:{srv.server_port}/api/cabinguard/events")
        assert live.sync_once() == 3
        assert s.pending_count() == 0
        assert len(_Sink.received[-1]["events"]) == 3
    finally:
        srv.shutdown()


def test_outbox_signs_batches_when_key_set(tmp_path, monkeypatch):
    import hashlib
    import hmac

    seen = {}

    class Sig(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            raw = self.rfile.read(int(self.headers["Content-Length"]))
            seen["ok"] = hmac.compare_digest(
                "sha256=" + hmac.new(b"test-key", raw, hashlib.sha256).hexdigest(),
                self.headers.get("X-CabinGuard-Signature", ""))
            self.send_response(200)
            self.end_headers()

        def log_message(self, *a):
            pass

    monkeypatch.setenv("CABINGUARD_SYNC_KEY", "test-key")
    s = EventStore(tmp_path / "e.db")
    fill(s, 1)
    srv = HTTPServer(("127.0.0.1", 0), Sig)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        assert OutboxSync(s, f"http://127.0.0.1:{srv.server_port}/x").sync_once() == 1
        assert seen["ok"]
    finally:
        srv.shutdown()
