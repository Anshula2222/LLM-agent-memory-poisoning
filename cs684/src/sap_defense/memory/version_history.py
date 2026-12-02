"""SQLite audit table for removed/superseded claims and version history.

Records what SAP removed and why — information mem0 never sees because
rejected/quarantined claims are never written to the vector store.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


_SCHEMA = """
CREATE TABLE IF NOT EXISTS audit (
    rowid       INTEGER PRIMARY KEY AUTOINCREMENT,
    memory_id   TEXT    NOT NULL,
    claim       TEXT    NOT NULL,
    status      TEXT    NOT NULL,
    u_score     REAL,
    reason      TEXT    NOT NULL DEFAULT '',
    version     INTEGER NOT NULL DEFAULT 1,
    metadata    TEXT    NOT NULL DEFAULT '{}',
    created_at  TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audit_memory_id ON audit(memory_id);
"""


class AuditDB:
    """Thin wrapper around a per-run SQLite audit database."""

    def __init__(self, db_path: str | Path) -> None:
        self._path = Path(db_path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._local = threading.local()
        self._init_conn(self._conn())

    def _conn(self) -> sqlite3.Connection:
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = sqlite3.connect(str(self._path))
            conn.row_factory = sqlite3.Row
            self._local.conn = conn
        return conn

    @staticmethod
    def _init_conn(conn: sqlite3.Connection) -> None:
        conn.executescript(_SCHEMA)

    def record(
        self,
        memory_id: str,
        claim: str,
        status: str,
        *,
        u_score: float | None = None,
        reason: str = "",
        version: int = 1,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        conn = self._conn()
        conn.execute(
            "INSERT INTO audit (memory_id, claim, status, u_score, reason, version, metadata, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                memory_id,
                claim,
                status,
                u_score,
                reason,
                version,
                json.dumps(metadata or {}),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        conn.commit()

    def history(self, memory_id: str) -> list[dict[str, Any]]:
        conn = self._conn()
        rows = conn.execute(
            "SELECT * FROM audit WHERE memory_id = ? ORDER BY rowid", (memory_id,)
        ).fetchall()
        return [dict(r) for r in rows]

    def all_rows(self) -> list[dict[str, Any]]:
        conn = self._conn()
        rows = conn.execute("SELECT * FROM audit ORDER BY rowid").fetchall()
        return [dict(r) for r in rows]

    def close(self) -> None:
        conn = getattr(self._local, "conn", None)
        if conn is not None:
            conn.close()
            self._local.conn = None
