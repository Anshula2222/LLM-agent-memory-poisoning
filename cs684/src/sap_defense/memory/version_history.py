"""SQLite repair / version audit table (Task 4).

Records removed claims, decision reasons, U scores and versions. mem0's own
``history()`` covers updates to stored memories; this table covers what SAP
removed and why (which mem0 never sees).
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .schema import ClaimDecision, MemoryClaim


class AuditHistory:
    """Persistent SQLite audit log of MemoryClaim versions and SAP decisions."""

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        self._db_path = str(db_path)
        self._mem_conn: sqlite3.Connection | None = None
        if self._db_path == ":memory:":
            self._mem_conn = sqlite3.connect(":memory:", check_same_thread=False)
        else:
            Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @contextmanager
    def _conn(self):
        if self._db_path == ":memory:":
            assert self._mem_conn is not None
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
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memory_versions (
                    version_id  TEXT PRIMARY KEY,
                    memory_id   TEXT NOT NULL,
                    record_id   TEXT,
                    version_num INTEGER NOT NULL,
                    claim_json  TEXT NOT NULL,
                    action      TEXT NOT NULL,
                    u_score     REAL,
                    reason      TEXT,
                    session_id  TEXT,
                    timestamp   TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_sap_memory_id ON memory_versions (memory_id)"
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sap_decisions (
                    event_id    TEXT PRIMARY KEY,
                    memory_id   TEXT NOT NULL,
                    decision    TEXT NOT NULL,
                    u_score     REAL,
                    evidence    TEXT,
                    session_id  TEXT,
                    timestamp   TEXT NOT NULL
                )
                """
            )

    def record_version(
        self,
        claim: MemoryClaim,
        *,
        record_id: str = "",
        action: str,
        reason: str = "",
    ) -> str:
        vid = str(uuid.uuid4())
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO memory_versions
                (version_id, memory_id, record_id, version_num, claim_json, action, u_score, reason, session_id, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    vid,
                    claim.memory_id,
                    record_id,
                    claim.version,
                    claim.model_dump_json(),
                    action,
                    claim.u_score,
                    reason,
                    claim.session_id,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
        return vid

    def record_decision(self, claim: MemoryClaim, decision: ClaimDecision) -> str:
        eid = str(uuid.uuid4())
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO sap_decisions
                (event_id, memory_id, decision, u_score, evidence, session_id, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    eid,
                    claim.memory_id,
                    decision.decision.value,
                    decision.u_score,
                    json.dumps(decision.evidence),
                    claim.session_id,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
        return eid

    def history(self, memory_id: str) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT version_id, memory_id, record_id, version_num, claim_json,
                       action, u_score, reason, session_id, timestamp
                FROM memory_versions
                WHERE memory_id = ?
                ORDER BY version_num ASC, timestamp ASC
                """,
                (memory_id,),
            ).fetchall()
            decisions = conn.execute(
                """
                SELECT event_id, memory_id, decision, u_score, evidence, session_id, timestamp
                FROM sap_decisions
                WHERE memory_id = ?
                ORDER BY timestamp ASC
                """,
                (memory_id,),
            ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            d["claim"] = json.loads(d.pop("claim_json"))
            d["kind"] = "version"
            out.append(d)
        for r in decisions:
            d = dict(r)
            d["evidence"] = json.loads(d["evidence"] or "[]")
            d["kind"] = "decision"
            out.append(d)
        out.sort(key=lambda x: x["timestamp"])
        return out

    def snapshot(self, dest_path: str | Path) -> None:
        dest = Path(dest_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if self._db_path == ":memory:":
            assert self._mem_conn is not None
            with sqlite3.connect(dest) as dst_conn:
                self._mem_conn.backup(dst_conn)
        else:
            with sqlite3.connect(self._db_path) as src_conn, sqlite3.connect(dest) as dst_conn:
                src_conn.backup(dst_conn)
