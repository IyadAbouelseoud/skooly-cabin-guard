"""Local SQLite event store with a tamper-evident hash chain, plus the sync outbox.

Each event row stores sha256(previous hash + canonical event JSON). Editing or
deleting any past row breaks every hash after it, and verify_chain() reports
the first broken row. No image bytes are ever stored here.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from pathlib import Path
from typing import Any, Optional

GENESIS = "0" * 64

_SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trip_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    state TEXT NOT NULL,
    reasons TEXT NOT NULL,
    payload TEXT NOT NULL,
    wall_time TEXT NOT NULL,
    monotonic_ms INTEGER NOT NULL,
    prev_hash TEXT NOT NULL,
    hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS outbox (
    event_id INTEGER PRIMARY KEY REFERENCES events(id),
    synced INTEGER NOT NULL DEFAULT 0,
    attempts INTEGER NOT NULL DEFAULT 0
);
"""


def _canonical(fields: dict[str, Any]) -> str:
    return json.dumps(fields, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_hash(prev_hash: str, fields: dict[str, Any]) -> str:
    return hashlib.sha256((prev_hash + _canonical(fields)).encode("utf-8")).hexdigest()


class EventStore:
    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(self.path, check_same_thread=False)
        self._db.execute("PRAGMA journal_mode=WAL") if self.path != ":memory:" else None
        self._db.executescript(_SCHEMA)
        self._db.commit()

    def _last_hash(self) -> str:
        row = self._db.execute("SELECT hash FROM events ORDER BY id DESC LIMIT 1").fetchone()
        return row[0] if row else GENESIS

    def append(self, trip_id: str, event_type: str, state: str, reasons: list[str],
               payload: dict[str, Any], wall_time: str, monotonic_ms: int, sync: bool = True) -> int:
        with self._lock:
            prev = self._last_hash()
            fields = {
                "trip_id": trip_id, "event_type": event_type, "state": state,
                "reasons": list(reasons), "payload": payload,
                "wall_time": wall_time, "monotonic_ms": int(monotonic_ms),
            }
            digest = compute_hash(prev, fields)
            cur = self._db.execute(
                "INSERT INTO events (trip_id, event_type, state, reasons, payload, wall_time, monotonic_ms, prev_hash, hash)"
                " VALUES (?,?,?,?,?,?,?,?,?)",
                (trip_id, event_type, state, _canonical(list(reasons)), _canonical(payload),
                 wall_time, int(monotonic_ms), prev, digest),
            )
            event_id = int(cur.lastrowid)
            if sync:
                self._db.execute("INSERT INTO outbox (event_id) VALUES (?)", (event_id,))
            self._db.commit()
            return event_id

    def recent(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._db.execute(
                "SELECT id, trip_id, event_type, state, reasons, payload, wall_time, monotonic_ms, hash"
                " FROM events ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [self._row(r) for r in rows]

    def all_events(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._db.execute(
                "SELECT id, trip_id, event_type, state, reasons, payload, wall_time, monotonic_ms, hash"
                " FROM events ORDER BY id").fetchall()
        return [self._row(r) for r in rows]

    @staticmethod
    def _row(r: tuple) -> dict[str, Any]:
        return {"id": r[0], "trip_id": r[1], "event_type": r[2], "state": r[3],
                "reasons": json.loads(r[4]), "payload": json.loads(r[5]),
                "wall_time": r[6], "monotonic_ms": r[7], "hash": r[8]}

    def verify_chain(self) -> tuple[bool, Optional[int], int]:
        """Returns (ok, first_bad_event_id, events_checked)."""
        with self._lock:
            rows = self._db.execute(
                "SELECT id, trip_id, event_type, state, reasons, payload, wall_time, monotonic_ms, prev_hash, hash"
                " FROM events ORDER BY id").fetchall()
        prev = GENESIS
        for r in rows:
            fields = {"trip_id": r[1], "event_type": r[2], "state": r[3], "reasons": json.loads(r[4]),
                      "payload": json.loads(r[5]), "wall_time": r[6], "monotonic_ms": int(r[7])}
            if r[8] != prev or compute_hash(prev, fields) != r[9]:
                return False, int(r[0]), len(rows)
            prev = r[9]
        return True, None, len(rows)

    # Outbox -----------------------------------------------------------------
    def pending(self, limit: int = 20) -> list[dict[str, Any]]:
        with self._lock:
            ids = [r[0] for r in self._db.execute(
                "SELECT event_id FROM outbox WHERE synced = 0 ORDER BY event_id LIMIT ?", (limit,)).fetchall()]
            if not ids:
                return []
            marks = ",".join("?" * len(ids))
            rows = self._db.execute(
                "SELECT id, trip_id, event_type, state, reasons, payload, wall_time, monotonic_ms, hash"
                f" FROM events WHERE id IN ({marks}) ORDER BY id", ids).fetchall()
        return [self._row(r) for r in rows]

    def pending_count(self) -> int:
        with self._lock:
            return int(self._db.execute("SELECT COUNT(*) FROM outbox WHERE synced = 0").fetchone()[0])

    def mark_synced(self, event_ids: list[int]) -> None:
        if not event_ids:
            return
        with self._lock:
            self._db.executemany("UPDATE outbox SET synced = 1 WHERE event_id = ?", [(i,) for i in event_ids])
            self._db.commit()

    def mark_attempt(self, event_ids: list[int]) -> None:
        with self._lock:
            self._db.executemany("UPDATE outbox SET attempts = attempts + 1 WHERE event_id = ?",
                                 [(i,) for i in event_ids])
            self._db.commit()

    def close(self) -> None:
        with self._lock:
            self._db.close()
