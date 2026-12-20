"""Black-box probe of the CabinGuard dashboard API. Run it from a laptop on the same network.

    python security/web_probe.py http://<board-ip>:8080            # board
    python security/web_probe.py http://127.0.0.1:8000             # simulator

Checks: state-changing requests without the custom header, cross-origin (CORS) exposure,
path traversal into config/code/logs, oversized and malformed bodies, PIN brute force
lockout, security headers. Writes results/security_probe.md for docs/SECURITY_REPORT.md.
Only point this at a device you own. It will trigger a 60 s PIN lockout on purpose.
"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def req(base, path, method="GET", body=None, headers=None, raw=None):
    data = raw if raw is not None else (None if body is None else json.dumps(body).encode())
    r = urllib.request.Request(base + path, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(r, timeout=5) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()
    except Exception as e:  # noqa: BLE001
        return 0, {}, str(e).encode()


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    base = sys.argv[1].rstrip("/")
    H = {"X-CabinGuard": "1", "Content-Type": "application/json"}
    results: list[tuple[str, bool, str]] = []

    def check(name, ok, detail=""):
        results.append((name, bool(ok), detail))
        print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")

    code, headers, body = req(base, "/api/status")
    check("status endpoint reachable", code == 200, f"HTTP {code}")
    check("Content-Security-Policy set", "default-src 'self'" in headers.get("Content-Security-Policy", ""))
    check("X-Content-Type-Options nosniff", headers.get("X-Content-Type-Options") == "nosniff")
    check("no CORS wildcard", headers.get("Access-Control-Allow-Origin") is None)
    check("no student names or faces in status", all(k not in body.decode(errors="ignore").lower()
                                                     for k in ("student_name", "face", "image_b64")))

    for path in ("/api/end_trip", "/api/confirm", "/api/close", "/api/ack"):
        code, *_ = req(base, path, "POST", {}, {"Content-Type": "application/json"})
        check(f"POST {path} without X-CabinGuard header refused", code == 403, f"HTTP {code}")
    code, *_ = req(base, "/api/end_trip", "POST", {}, {"Content-Type": "text/plain"})
    check("simple cross-site form POST refused (CSRF)", code == 403, f"HTTP {code}")

    for path in ("/../config/policy.json", "/%2e%2e/config/policy.json", "/..%2f..%2fetc/passwd",
                 "/assets/../../python/main.py", "//etc/passwd", "/data/events.db", "/../data/events.db"):
        code, _, body = req(base, path)
        check(f"traversal {path}", code == 404 and b"confirm_pin" not in body, f"HTTP {code}")

    code, *_ = req(base, "/api/ack", "POST", headers=H, raw=b"[" * 5000)
    check("malformed JSON rejected cleanly", code == 400, f"HTTP {code}")
    code, *_ = req(base, "/api/ack", "POST", headers=H, raw=b'{"a":"' + b"x" * 200_000 + b'"}')
    check("oversized body does not crash the server", code in (400, 409), f"HTTP {code}")
    code, *_ = req(base, "/api/status")
    check("server still alive after bad input", code == 200, f"HTTP {code}")

    codes = [req(base, "/api/confirm", "POST", {"pin": f"{i:04d}x"}, H)[0] for i in range(7)]
    status = json.loads(req(base, "/api/status")[2] or b"{}")
    code, _, body = req(base, "/api/confirm", "POST", {"pin": "0000x"}, H)
    locked = b"PIN_LOCKED" in body
    check("PIN brute force locks out after repeated failures", locked, f"codes {codes} then {code}")
    check("trip still locked after attack", status.get("trip_locked", True) is True)

    Path("results").mkdir(exist_ok=True)
    lines = [f"# Security probe: {base}", f"Run at {datetime.now(timezone.utc).isoformat(timespec='seconds')}", "",
             "| Check | Result | Detail |", "|---|---|---|"]
    lines += [f"| {n} | {'PASS' if ok else '**FAIL**'} | {d} |" for n, ok, d in results]
    passed = sum(ok for _, ok, _ in results)
    lines += ["", f"**{passed}/{len(results)} passed.**"]
    Path("results/security_probe.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n{passed}/{len(results)} passed -> results/security_probe.md")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
