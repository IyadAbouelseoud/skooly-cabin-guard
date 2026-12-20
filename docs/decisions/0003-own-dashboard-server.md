# 0003: Own stdlib dashboard server on port 8080

**Status:** accepted, pending OPEN_QUESTIONS Q6 · **Date:** 2026-12-20

**Context.** App Lab has a WebUI brick, but its API may change between versions and the simulator must run on a
laptop without App Lab.

**Decision.** Serve the dashboard and API with Python's `http.server` (no dependencies) on port 8080, same code
in the simulator and on the board.

**Consequences.** If App Lab blocks the port, fall back to serving the same `assets/` through the WebUI brick.
Security headers, CSRF header and PIN lockout are our responsibility (see SECURITY_REPORT).
