"""A tiny stand-in for the Skooly school server, for the offline-outbox demo.

    python tools/mock_skooly.py            # listens on http://127.0.0.1:8090
    python tools/mock_skooly.py --lan      # reachable from the UNO Q on the local Wi-Fi

CabinGuard POSTs event summaries to /api/cabinguard/events when it is online.
Open http://127.0.0.1:8090 to see what arrived. It stores nothing on disk.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import html
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RECEIVED: list[dict] = []
LOCK = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def do_POST(self):
        if self.path != "/api/cabinguard/events":
            self.send_error(404)
            return
        length = min(int(self.headers.get("Content-Length") or 0), 1_000_000)
        raw = self.rfile.read(length)
        key = os.environ.get("CABINGUARD_SYNC_KEY", "")
        if key:
            want = "sha256=" + hmac.new(key.encode(), raw, hashlib.sha256).hexdigest()
            if not hmac.compare_digest(want, self.headers.get("X-CabinGuard-Signature", "")):
                print("REJECTED batch: bad or missing signature")
                self.send_error(401)
                return
        try:
            data = json.loads(raw)
        except ValueError:
            self.send_error(400)
            return
        events = data.get("events", []) if isinstance(data, dict) else []
        with LOCK:
            RECEIVED.extend(events)
        for e in events:
            print(f"received event {e.get('id')} trip {e.get('trip_id')} {e.get('event_type')} {e.get('state')}")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"ok": true}')

    def do_GET(self):
        with LOCK:
            rows = list(reversed(RECEIVED[-100:]))
        body = "".join(
            f"<tr><td>{html.escape(str(e.get('id')))}</td><td>{html.escape(str(e.get('trip_id')))}</td>"
            f"<td>{html.escape(str(e.get('event_type')))}</td><td>{html.escape(str(e.get('state')))}</td>"
            f"<td>{html.escape(', '.join(e.get('reasons', [])))}</td><td>{html.escape(str(e.get('wall_time')))}</td></tr>"
            for e in rows)
        page = ("<!doctype html><meta charset=utf-8><meta http-equiv=refresh content=2>"
                "<title>Mock Skooly server</title><body style='font-family:sans-serif'>"
                f"<h2>Mock Skooly school server: {len(RECEIVED)} CabinGuard events received</h2>"
                "<p>Stand-in for the real Skooly backend. Demo only.</p>"
                "<table border=1 cellpadding=6><tr><th>Event</th><th>Trip</th><th>Type</th><th>State</th>"
                f"<th>Reasons</th><th>Board time</th></tr>{body}</table>")
        data = page.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8090)
    ap.add_argument("--lan", action="store_true")
    args = ap.parse_args()
    host = "0.0.0.0" if args.lan else "127.0.0.1"
    print(f"Mock Skooly server on http://{host}:{args.port}")
    ThreadingHTTPServer((host, args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
