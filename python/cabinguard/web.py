"""Local dashboard server (Python standard library only, works with no internet).

Serves assets/ and a small JSON API. Every POST must carry the header
`X-CabinGuard: 1`, which a cross-site HTML form cannot send, and the human
confirmation also needs the PIN from config/policy.json.
"""
from __future__ import annotations

import json
import mimetypes
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Optional
from urllib.parse import parse_qs, urlparse

from .service import CabinGuardService, ServiceError

ASSETS_DIR = Path(__file__).resolve().parents[2] / "assets"


def make_handler(service: CabinGuardService, assets: Path = ASSETS_DIR,
                 sim_hooks: Optional[dict[str, Callable[[dict], Any]]] = None):
    assets = assets.resolve()

    class Handler(BaseHTTPRequestHandler):
        server_version = "CabinGuard"

        def log_message(self, fmt: str, *args: Any) -> None:  # keep the console quiet
            return

        def _send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code: int, data: Any) -> None:
            self._send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def do_GET(self) -> None:  # noqa: N802
            url = urlparse(self.path)
            q = parse_qs(url.query)
            lang = "ar" if q.get("lang", ["en"])[0] == "ar" else "en"
            if url.path == "/api/status":
                return self._json(200, service.status(lang))
            if url.path == "/api/events":
                limit = max(1, min(500, int(q.get("limit", ["50"])[0])))
                return self._json(200, service.store.recent(limit))
            if url.path == "/api/verify_chain":
                ok, bad, n = service.store.verify_chain()
                return self._json(200, {"ok": ok, "first_bad_event": bad, "events": n})
            if url.path == "/api/setup":
                return self._json(200, service.setup_info())
            if url.path == "/api/view.jpg":
                jpg = service.view_jpeg()
                return self._send(200, jpg, "image/jpeg") if jpg else self._json(404, {"error": "no view yet"})
            if url.path == "/api/sim/scenarios" and sim_hooks:
                return self._json(200, sim_hooks["list"]({}))
            rel = "index.html" if url.path in ("/", "") else url.path.lstrip("/")
            target = (assets / rel).resolve()
            if assets not in target.parents and target != assets / "index.html":
                return self._json(404, {"error": "not found"})
            if not target.is_file():
                return self._json(404, {"error": "not found"})
            ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype in ("application/javascript",):
                ctype += "; charset=utf-8"
            return self._send(200, target.read_bytes(), ctype)

        def do_POST(self) -> None:  # noqa: N802
            if self.headers.get("X-CabinGuard") != "1":
                return self._json(403, {"error": "missing X-CabinGuard header"})
            length = min(int(self.headers.get("Content-Length") or 0), 4096)
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
                if not isinstance(body, dict):
                    raise ValueError
            except ValueError:
                return self._json(400, {"error": "body must be a JSON object"})
            path = urlparse(self.path).path
            try:
                if path == "/api/end_trip":
                    service.end_trip(truth=body.get("truth"))
                elif path == "/api/ack":
                    service.acknowledge()
                elif path == "/api/confirm":
                    service.confirm(str(body.get("pin", "")), bool(body.get("hazard_resolved", False)))
                elif path == "/api/close":
                    service.close_trip()
                elif path == "/api/test_outputs":
                    service.test_outputs()
                elif path == "/api/zones":
                    service.save_zones(str(body.get("pin", "")), body.get("zones"))
                elif path == "/api/sim/scenario" and sim_hooks:
                    sim_hooks["set"](body)
                else:
                    return self._json(404, {"error": "not found"})
            except ServiceError as exc:
                return self._json(HTTPStatus.CONFLICT, {"error": exc.code, "message": exc.message})
            except KeyError as exc:
                return self._json(400, {"error": "bad request", "message": str(exc)})
            return self._json(200, {"ok": True})

    return Handler


def serve(service: CabinGuardService, host: str, port: int,
          sim_hooks: Optional[dict[str, Callable[[dict], Any]]] = None,
          block: bool = True) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), make_handler(service, sim_hooks=sim_hooks))
    if block:
        server.serve_forever()
    else:
        threading.Thread(target=server.serve_forever, name="cabinguard-web", daemon=True).start()
    return server
