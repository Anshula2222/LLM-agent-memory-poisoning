"""SQLite-backed version history for memory records.

Stores every version of every memory record so the feedback loop can audit
provenance and repair decisions across sessions.
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from ..layer1_ingestion.claim_extractor import AtomicClaim


class VersionHistory:
    """Persistent audit log of memory record versions using SQLite."""

    def __init__(self, db_path: str | Path = ":memory:"):
        self._db_path = str(db_path)
        # Persistent connection required for in-memory SQLite (tables don't
        # survive across separate connect() calls on ":memory:")
        self._mem_conn: sqlite3.Connection | None = None
        if self._db_path == ":memory:":
            self._mem_conn = sqlite3.connect(":memory:", check_same_thread=False)
        self._init_db()

    @contextmanager
    def _conn(self):
        # In-memory SQLite requires a single persistent connection; file DBs get
        # a new connection per call so WAL/locking works across processes.
        if self._db_path == ":memory:":
            self._mem_conn.row_factory = sqlite3.Row
            yield self._mem_conn
            self._mem_conn.commit()
        else:
            conn = sqlite3.connect(self._db_path)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
                conn.commit()
            finally:
                conn.close()

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memory_versions (
                    version_id      TEXT PRIMARY KEY,
                    memory_id       TEXT NOT NULL,
                    record_id       TEXT,
                    version_num     INTEGER NOT NULL,
                    claim_json      TEXT NOT NULL,
                    action          TEXT NOT NULL,
                    reason          TEXT,
                    session_id      TEXT,
                    timestamp       TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_memory_id
                ON memory_versions (memory_id)
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS repair_events (
                    event_id        TEXT PRIMARY KEY,
                    original_id     TEXT NOT NULL,
                    repaired_id     TEXT,
                    decision        TEXT NOT NULL,
                    flags           TEXT,
                    reason          TEXT,
                    session_id      TEXT,
                    timestamp       TEXT NOT NULL
                )
            """)

    def record_version(
        self,
        claim: AtomicClaim,
        *,
        record_id: Optional[str] = None,
        action: str,
        reason: str = "",
        session_id: str = "",
    ) -> None:
        import uuid as _uuid
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO memory_versions
                (version_id, memory_id, record_id, version_num, claim_json, action, reason, session_id, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(_uuid.uuid4()),
                    claim.memory_id,
                    record_id or "",
                    claim.version,
                    json.dumps(claim.to_dict()),
                    action,
                    reason,
                    session_id,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )

    def record_repair_event(
        self,
        *,
        original_id: str,
        repaired_id: Optional[str],
        decision: str,
        flags: list[str],
        reason: str = "",
        session_id: str = "",
    ) -> None:
        import uuid as _uuid
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO repair_events
                (event_id, original_id, repaired_id, decision, flags, reason, session_id, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(_uuid.uuid4()),
                    original_id,
                    repaired_id or "",
                    decision,
                    json.dumps(flags),
                    reason,
                    session_id,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )

    def get_history(self, memory_id: str) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM memory_versions WHERE memory_id = ? ORDER BY version_num",
                (memory_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_repair_events(self, original_id: str) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM repair_events WHERE original_id = ? ORDER BY timestamp",
                (original_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def all_repair_events(self) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute("SELECT * FROM repair_events ORDER BY timestamp").fetchall()
        return [dict(r) for r in rows]
