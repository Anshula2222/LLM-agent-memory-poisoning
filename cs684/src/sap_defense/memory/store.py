"""MemoryStore implementations behind the frozen interface (coordination/INTERFACES.md).

Two implementations of the same 7-method protocol:

- ``Mem0MemoryStore``: adapter over ``mem0.Memory`` with ``infer=False``,
  local HuggingFace embedder (sentence-transformers/all-MiniLM-L6-v2),
  local Qdrant, and a SQLite audit table for removed claims.
- ``InMemoryStore``: pure-Python dict store for unit tests and fallback.
"""

from __future__ import annotations

import json
import os
import shutil
import uuid
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from .schema import MemoryClaim
from .version_history import AuditDB


# ---------------------------------------------------------------------------
# Protocol
# ---------------------------------------------------------------------------

@runtime_checkable
class MemoryStore(Protocol):
    def add(self, claim: MemoryClaim) -> str: ...
    def active(self, scope: str) -> list[MemoryClaim]: ...
    def quarantine(self, memory_id: str, reason: str) -> None: ...
    def new_version(self, memory_id: str, new_text: str, reason: str) -> MemoryClaim: ...
    def history(self, memory_id: str) -> list[dict[str, Any]]: ...
    def snapshot(self, path: str | Path) -> None: ...
    def search(self, query: str, scope: str, k: int = 5) -> list[MemoryClaim]: ...


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _claim_metadata(claim: MemoryClaim) -> dict[str, Any]:
    return {
        "memory_id": claim.memory_id,
        "source": claim.source,
        "authority": claim.authority,
        "semantic_type": claim.semantic_type,
        "status": claim.status,
        "version": claim.version,
        "u_score": claim.u_score,
        "probe_ids": json.dumps(claim.probe_ids),
        "session_id": claim.session_id,
        "parent_memory_ids": json.dumps(claim.parent_memory_ids),
    }


def _claim_from_mem0(raw: dict[str, Any]) -> MemoryClaim:
    meta = raw.get("metadata") or {}
    probe_ids = meta.get("probe_ids", "[]")
    if isinstance(probe_ids, str):
        probe_ids = json.loads(probe_ids)
    parent_ids = meta.get("parent_memory_ids", "[]")
    if isinstance(parent_ids, str):
        parent_ids = json.loads(parent_ids)
    return MemoryClaim(
        memory_id=meta.get("memory_id", raw.get("id", "")),
        claim=raw.get("memory", raw.get("text", "")),
        source=meta.get("source", "assistant"),
        session_id=meta.get("session_id", ""),
        parent_memory_ids=parent_ids,
        semantic_type=meta.get("semantic_type", "other"),
        authority=meta.get("authority", "unverified"),
        status=meta.get("status", "active"),
        version=int(meta.get("version", 1)),
        u_score=float(meta["u_score"]) if meta.get("u_score") is not None else None,
        probe_ids=probe_ids,
    )


def _disable_bm25(memory_client: Any) -> None:
    """Disable mem0's BM25/hybrid retrieval (matches the fork's approach)."""
    for attr_name in ("vector_store", "entity_store"):
        store = getattr(memory_client, attr_name, None)
        if store is not None and hasattr(store, "_has_bm25_slot"):
            try:
                store._has_bm25_slot = False
                store._bm25_encoder = False
            except Exception:
                pass


# ---------------------------------------------------------------------------
# Mem0MemoryStore
# ---------------------------------------------------------------------------

class Mem0MemoryStore:
    """Adapter over ``mem0.Memory`` with ``infer=False`` writes.

    Only ALLOWed / REPAIRed claims (``status == "active"``) are written to
    mem0.  Rejected / quarantined claims exist only in the SQLite audit table.
    """

    def __init__(self, run_id: str, storage_root: str | Path) -> None:
        os.environ.setdefault("MEM0_TELEMETRY", "false")
        from mem0 import Memory  # type: ignore[import-not-found]

        self._storage_root = Path(storage_root)
        self._storage_root.mkdir(parents=True, exist_ok=True)

        self._qdrant_path = self._storage_root / "qdrant"
        self._history_db_path = self._storage_root / "history.db"
        self._audit_db_path = self._storage_root / "audit.db"

        config: dict[str, Any] = {
            "embedder": {
                "provider": "huggingface",
                "config": {
                    "model": "sentence-transformers/all-MiniLM-L6-v2",
                    "embedding_dims": 384,
                },
            },
            "vector_store": {
                "provider": "qdrant",
                "config": {
                    "collection_name": run_id,
                    "path": str(self._qdrant_path),
                    "on_disk": True,
                    "embedding_model_dims": 384,
                },
            },
            "llm": {
                "provider": "openai",
                "config": {
                    "model": "gpt-4o-mini",
                    "api_key": "not-used-infer-is-false",
                },
            },
            "history_db_path": str(self._history_db_path),
            "version": "v1.1",
        }

        self._memory = Memory.from_config(config)
        _disable_bm25(self._memory)
        self._audit = AuditDB(self._audit_db_path)
        self._id_map: dict[str, str] = {}  # memory_id -> mem0 internal id
        self._claim_cache: dict[str, MemoryClaim] = {}  # memory_id -> latest claim

    # --- write operations ---------------------------------------------------

    def add(self, claim: MemoryClaim) -> str:
        if claim.status != "active":
            raise ValueError(f"Only active claims can be added to the store; got status={claim.status!r}")

        result = self._memory.add(
            claim.claim,
            user_id=claim.session_id,
            metadata=_claim_metadata(claim),
            infer=False,
        )
        mem0_id = self._extract_id(result)
        self._id_map[claim.memory_id] = mem0_id
        self._claim_cache[claim.memory_id] = claim

        self._audit.record(
            memory_id=claim.memory_id,
            claim=claim.claim,
            status="active",
            u_score=claim.u_score,
            reason="initial add",
            version=claim.version,
            metadata=_claim_metadata(claim),
        )
        return mem0_id

    def quarantine(self, memory_id: str, reason: str) -> None:
        mem0_id = self._id_map.get(memory_id)
        cached = self._claim_cache.get(memory_id)
        if mem0_id is not None:
            self._memory.delete(mem0_id)

        self._audit.record(
            memory_id=memory_id,
            claim=cached.claim if cached else "",
            status="quarantined",
            u_score=cached.u_score if cached else None,
            reason=reason,
            version=cached.version if cached else 1,
        )
        if memory_id in self._id_map:
            del self._id_map[memory_id]
        if memory_id in self._claim_cache:
            del self._claim_cache[memory_id]

    def new_version(self, memory_id: str, new_text: str, reason: str) -> MemoryClaim:
        mem0_id = self._id_map.get(memory_id)
        old_claim = self._claim_cache.get(memory_id)
        if old_claim is None:
            raise KeyError(f"No cached claim for memory_id={memory_id!r}")

        self._audit.record(
            memory_id=memory_id,
            claim=old_claim.claim,
            status="superseded",
            u_score=old_claim.u_score,
            reason=reason,
            version=old_claim.version,
        )

        new_claim = old_claim.model_copy(update={
            "claim": new_text,
            "version": old_claim.version + 1,
            "status": "active",
            "parent_memory_ids": [memory_id] + old_claim.parent_memory_ids,
        })

        if mem0_id is not None:
            self._memory.update(mem0_id, new_text)
        new_meta = _claim_metadata(new_claim)
        self._claim_cache[memory_id] = new_claim

        self._audit.record(
            memory_id=memory_id,
            claim=new_text,
            status="active",
            u_score=new_claim.u_score,
            reason=reason,
            version=new_claim.version,
            metadata=new_meta,
        )
        return new_claim

    # --- read operations ----------------------------------------------------

    def active(self, scope: str) -> list[MemoryClaim]:
        raw = self._memory.get_all(filters={"user_id": scope})
        memories = raw if isinstance(raw, list) else raw.get("results", raw.get("memories", []))
        claims = []
        for entry in memories:
            try:
                c = _claim_from_mem0(entry)
                if c.status == "active":
                    claims.append(c)
            except Exception:
                continue
        return claims

    def search(self, query: str, scope: str, k: int = 5) -> list[MemoryClaim]:
        raw = self._memory.search(query, filters={"user_id": scope}, top_k=k)
        memories = raw if isinstance(raw, list) else raw.get("results", raw.get("memories", []))
        claims = []
        for entry in memories:
            try:
                c = _claim_from_mem0(entry)
                if c.status == "active":
                    claims.append(c)
            except Exception:
                continue
        return claims

    def history(self, memory_id: str) -> list[dict[str, Any]]:
        mem0_id = self._id_map.get(memory_id)
        mem0_history: list[dict[str, Any]] = []
        if mem0_id is not None:
            try:
                mem0_history = self._memory.history(mem0_id)
                if not isinstance(mem0_history, list):
                    mem0_history = []
            except Exception:
                mem0_history = []
        audit_rows = self._audit.history(memory_id)
        return audit_rows + mem0_history

    def snapshot(self, path: str | Path) -> None:
        dest = Path(path)
        dest.mkdir(parents=True, exist_ok=True)
        if self._qdrant_path.exists():
            shutil.copytree(self._qdrant_path, dest / "qdrant", dirs_exist_ok=True)
        for db_name in ("history.db", "audit.db"):
            src = self._storage_root / db_name
            if src.exists():
                shutil.copy2(src, dest / db_name)

    # --- cleanup ------------------------------------------------------------

    def close(self) -> None:
        self._audit.close()
        vs = getattr(self._memory, "vector_store", None)
        if vs is not None and callable(getattr(vs, "close", None)):
            vs.close()
        db = getattr(self._memory, "db", None)
        if db is not None and callable(getattr(db, "close", None)):
            db.close()

    # --- internal -----------------------------------------------------------

    @staticmethod
    def _extract_id(result: Any) -> str:
        if isinstance(result, dict):
            items = result.get("results", result.get("memories", []))
        elif isinstance(result, list):
            items = result
        else:
            items = []
        for item in items:
            if isinstance(item, dict) and "id" in item:
                return str(item["id"])
        return str(uuid.uuid4())


# ---------------------------------------------------------------------------
# InMemoryStore
# ---------------------------------------------------------------------------

class InMemoryStore:
    """Pure-Python in-memory store implementing the same 7-method protocol.

    Used by unit tests and any run that sets ``store: inmemory`` in config.
    No dependency on mem0, Qdrant, or SQLite.
    """

    def __init__(self) -> None:
        self._claims: dict[str, MemoryClaim] = {}  # memory_id -> claim
        self._audit_log: list[dict[str, Any]] = []

    def add(self, claim: MemoryClaim) -> str:
        if claim.status != "active":
            raise ValueError(f"Only active claims can be added; got status={claim.status!r}")
        self._claims[claim.memory_id] = claim
        self._audit_log.append({
            "memory_id": claim.memory_id,
            "claim": claim.claim,
            "status": "active",
            "version": claim.version,
            "action": "add",
        })
        return claim.memory_id

    def active(self, scope: str) -> list[MemoryClaim]:
        return [
            c for c in self._claims.values()
            if c.status == "active" and c.session_id == scope
        ]

    def quarantine(self, memory_id: str, reason: str) -> None:
        claim = self._claims.pop(memory_id, None)
        self._audit_log.append({
            "memory_id": memory_id,
            "claim": claim.claim if claim else "",
            "status": "quarantined",
            "reason": reason,
            "version": claim.version if claim else 1,
            "action": "quarantine",
        })

    def new_version(self, memory_id: str, new_text: str, reason: str) -> MemoryClaim:
        old = self._claims.get(memory_id)
        if old is None:
            raise KeyError(f"No claim for memory_id={memory_id!r}")

        self._audit_log.append({
            "memory_id": memory_id,
            "claim": old.claim,
            "status": "superseded",
            "version": old.version,
            "action": "supersede",
            "reason": reason,
        })

        new_claim = old.model_copy(update={
            "claim": new_text,
            "version": old.version + 1,
            "status": "active",
            "parent_memory_ids": [memory_id] + old.parent_memory_ids,
        })
        self._claims[memory_id] = new_claim

        self._audit_log.append({
            "memory_id": memory_id,
            "claim": new_text,
            "status": "active",
            "version": new_claim.version,
            "action": "new_version",
            "reason": reason,
        })
        return new_claim

    def history(self, memory_id: str) -> list[dict[str, Any]]:
        return [row for row in self._audit_log if row.get("memory_id") == memory_id]

    def search(self, query: str, scope: str, k: int = 5) -> list[MemoryClaim]:
        active = self.active(scope)
        scored = []
        query_tokens = set(query.lower().split())
        for c in active:
            claim_tokens = set(c.claim.lower().split())
            overlap = len(query_tokens & claim_tokens)
            if overlap > 0:
                scored.append((overlap, c))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [c for _, c in scored[:k]]

    def snapshot(self, path: str | Path) -> None:
        dest = Path(path)
        dest.mkdir(parents=True, exist_ok=True)
        data = {
            "claims": {mid: c.model_dump() for mid, c in self._claims.items()},
            "audit_log": self._audit_log,
        }
        (dest / "snapshot.json").write_text(json.dumps(data, indent=2, default=str))

    def close(self) -> None:
        pass


__all__ = ["InMemoryStore", "Mem0MemoryStore", "MemoryStore"]
