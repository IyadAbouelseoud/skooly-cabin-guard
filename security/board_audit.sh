#!/usr/bin/env bash
# Board-side audit for the security report. Run on the UNO Q while the app is running.
#   bash security/board_audit.sh > results/board_audit.txt
# Read-only: it changes nothing.
set -uo pipefail
echo "== CabinGuard board audit $(date -u +%FT%TZ)"
echo; echo "== Listening ports (expect the dashboard port and App Lab's own services only)"
(ss -tulpn 2>/dev/null || netstat -tulpn 2>/dev/null) | sed -n '1,40p'
echo; echo "== Established outbound connections (offline mode: expect none to the internet)"
ss -tnp state established 2>/dev/null | grep -v '127.0.0.1\|::1' | sed -n '1,40p' || true
echo; echo "== Who runs the app (should not be root)"
ps -eo user,pid,cmd | grep -E 'python.*main.py|cabinguard' | grep -v grep || echo "app process not found"
echo; echo "== Data folder permissions"
APP_DIR="$(cd "$(dirname "$0")/.." && pwd)"
ls -la "$APP_DIR/data" 2>/dev/null || echo "no data folder yet"
echo; echo "== Secrets in the app folder (expect none)"
grep -rIlE '(AKIA[0-9A-Z]{16}|ghp_[0-9A-Za-z]{36}|-----BEGIN (RSA|EC|OPENSSH) PRIVATE KEY)' "$APP_DIR" 2>/dev/null || echo "none found"
echo; echo "== Model files and hashes"
for f in "$APP_DIR"/models/*.eim; do [ -e "$f" ] && sha256sum "$f"; done 2>/dev/null || true
echo; echo "== Done"
