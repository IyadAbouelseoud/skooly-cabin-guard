# Security report

Scope: the CabinGuard dashboard/API on the board, the board itself, the Linux↔MCU Bridge, the event log and
the sync channel. Tests run against our own device only.

## Threat model (STRIDE, short)

| Threat | Example | Control | Test |
|---|---|---|---|
| Spoofing | A phone on the venue Wi-Fi confirms a trip | PIN with lockout (5 tries → 60 s); URGENT also needs "hazard resolved" | `web_probe.py`, `test_pin_lockout_after_repeated_failures` |
| Tampering | Edit the log to hide a missed alarm | SHA-256 hash chain over every event | `test_tampering_is_detected`, `verify_log_chain.py --tamper-demo` |
| Tampering | Forged sync batch to Skooly | Optional HMAC-SHA256 signature (`CABINGUARD_SYNC_KEY` from the environment) | `test_outbox_signs_batches_when_key_set` |
| Repudiation | "Nobody pressed confirm" | Every action is logged with time, state and previous state | event log |
| Information disclosure | Read config, code or the database over HTTP | Static files served only from `assets/`, resolved-path check | path-traversal tests (7 cases) |
| Information disclosure | Camera frames leak | Frames processed in memory only; never written or sent | `security/no_frames_on_disk.sh` |
| Denial of service | Malformed or huge request body | Body capped at 4 KB, JSON validated, threaded server | `web_probe.py` |
| Denial of service | Junk from the MCU link | Parser rejects malformed, NaN, inf, negative age → FAULT/missing | `tests/test_fuzz.py` (5,000 random inputs) |
| Elevation | Cross-site page triggers End trip / Confirm | State-changing POSTs need header `X-CabinGuard: 1` (browsers cannot send it cross-site without a CORS preflight, which we never allow); strict CSP | `web_probe.py` CSRF check |

## Results

| Test | Simulator (laptop) | Board |
|---|---|---|
| `security/web_probe.py` | 22/22 PASS (Dec 2026) | __ / 22 |
| `security/no_frames_on_disk.sh` | n/a | |
| `security/board_audit.sh` (open ports, outbound connections, user) | n/a | |
| Fuzzing of the Bridge parser | PASS, found and fixed a bug: NaN readings were accepted as valid | n/a |

## Known limitations (accepted for the prototype)

- HTTP, not HTTPS, on the local network; the dashboard should sit on a closed network (the bus's own AP).
- The PIN is a shared secret in `policy.json`; production would use per-driver credentials.
- Anyone on the network can read `/api/status` (no personal data in it).
- App Lab and board OS hardening are as shipped; we did not change system settings.
