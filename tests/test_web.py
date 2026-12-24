"""HTTP API: header gate, PIN gate, static path traversal, security headers."""
import json
import urllib.error
import urllib.request

import pytest

from cabinguard.web import serve
from helpers import make_service


@pytest.fixture
def server():
    svc, holder, *_ = make_service("empty")
    svc.end_trip = (lambda orig: (lambda truth=None, background=True: orig(truth=truth, background=False)))(svc.end_trip)
    hooks = {"list": lambda _: {"current": holder.scenario.name}, "set": lambda b: holder.set(b["name"])}
    srv = serve(svc, "127.0.0.1", 0, sim_hooks=hooks, block=False)
    yield f"http://127.0.0.1:{srv.server_port}", svc
    srv.shutdown()


def call(url, method="GET", body=None, header=True):
    req = urllib.request.Request(url, method=method, data=None if body is None else json.dumps(body).encode())
    if header:
        req.add_header("X-CabinGuard", "1")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def test_status_and_security_headers(server):
    base, _ = server
    code, headers, body = call(base + "/api/status")
    assert code == 200 and json.loads(body)["state"] == "TRIP_ACTIVE"
    assert "default-src 'self'" in headers["Content-Security-Policy"]
    assert headers["X-Content-Type-Options"] == "nosniff"


def test_post_without_header_is_refused(server):
    base, svc = server
    code, *_ = call(base + "/api/end_trip", "POST", {}, header=False)
    assert code == 403 and svc.sm.state.value == "TRIP_ACTIVE"


def test_full_flow_over_http(server):
    base, svc = server
    assert call(base + "/api/end_trip", "POST", {"truth": "empty"})[0] == 200
    assert svc.sm.state.value == "CLEAR_CANDIDATE"
    assert call(base + "/api/close", "POST", {})[0] == 409
    assert call(base + "/api/confirm", "POST", {"pin": "wrong"})[0] == 409
    assert call(base + "/api/confirm", "POST", {"pin": svc.policy["confirm_pin"]})[0] == 200
    assert call(base + "/api/close", "POST", {})[0] == 200
    ok, bad, n = svc.store.verify_chain()
    code, _, body = call(base + "/api/verify_chain")
    assert json.loads(body)["ok"] is True and ok


@pytest.mark.parametrize("path", ["/../config/policy.json", "/%2e%2e/config/policy.json",
                                  "/..%2fpython/main.py", "/assets/../../CLAUDE.md"])
def test_path_traversal_blocked(server, path):
    base, _ = server
    code, _, body = call(base + path)
    assert code == 404, body[:80]


def test_bad_json_and_unknown_route(server):
    base, _ = server
    req = urllib.request.Request(base + "/api/ack", method="POST", data=b"[1,2]",
                                 headers={"X-CabinGuard": "1"})
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(req, timeout=5)
    assert e.value.code == 400
    assert call(base + "/api/nope", "POST", {})[0] == 404


def test_dashboard_served(server):
    base, _ = server
    code, headers, body = call(base + "/")
    assert code == 200 and b"CabinGuard" in body


def test_setup_page_routes(server):
    base, svc = server
    assert json.loads(call(base + "/api/setup")[2])["parts"]["thermo"] is True
    assert call(base + "/api/view.jpg")[0] == 404  # the simulator has no camera
    assert call(base + "/api/test_outputs", "POST", {})[0] == 200
    assert call(base + "/api/zones", "POST", {"pin": "0000", "zones": {}})[0] == 409
    ok = {"pin": svc.policy["confirm_pin"], "zones": {"1A": [10, 10, 100, 100]}}
    assert call(base + "/api/zones", "POST", ok)[0] == 200
    assert call(base + "/setup.html")[0] == 200
