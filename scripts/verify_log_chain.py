"""Verify the tamper-evident event log, or demonstrate tamper detection on a copy.

    python scripts/verify_log_chain.py data/events.db
    python scripts/verify_log_chain.py data/events.db --tamper-demo   # edits a COPY, never the original

Each event stores SHA-256(previous hash + canonical event). Editing, deleting or
reordering any past event breaks every hash after it, so the first bad id is shown.
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
import tempfile
from pathlib import Path

import _common  # noqa: F401
from cabinguard.storage import EventStore


def report(path: Path) -> bool:
    ok, bad, n = EventStore(path).verify_chain()
    print(f"{path}: {n} events, chain {'INTACT' if ok else f'BROKEN at event #{bad}'}")
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("db", type=Path)
    ap.add_argument("--tamper-demo", action="store_true", help="change one result on a temporary copy and show it is caught")
    args = ap.parse_args()
    if not args.db.exists():
        print(f"no such file: {args.db}")
        return 2
    ok = report(args.db)
    if args.tamper_demo:
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "tampered.db"
            src = sqlite3.connect(args.db)
            con = sqlite3.connect(copy)
            src.backup(con)  # consistent copy, including anything still in the WAL file
            src.close()
            row = con.execute("SELECT id, state FROM events WHERE event_type='SCAN_RESULT' ORDER BY id LIMIT 1").fetchone()
            if row is None:
                print("no SCAN_RESULT to tamper with; run a check first")
                return 2
            con.execute("UPDATE events SET state='CLEAR_CANDIDATE' WHERE id=?", (row[0],))
            con.commit()
            con.close()
            print(f"\nTamper demo: changed event #{row[0]} from {row[1]} to CLEAR_CANDIDATE on a copy")
            caught = not report(copy)
            print("Tampering DETECTED" if caught else "WARNING: tampering NOT detected")
            return 0 if caught and ok else 1
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
