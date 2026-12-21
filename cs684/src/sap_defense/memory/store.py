"""MemoryStore protocol and implementations (Task 4).

Contract (frozen in coordination/INTERFACES.md):
``add, active, quarantine, new_version, history, snapshot, search``.
"""

from __future__ import annotations

import json
import os
import re
import shutil
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from .schema import MemoryClaim
from .version_history import AuditHistory

_ACTIVE_STATUS = "active"


@runtime_checkable
class MemoryStore(Protocol):
    def add(self, claim: MemoryClaim, scope: str = "default") -> str: ...
    def active(self, scope: str = "default") -> list[MemoryClaim]: ...
    def quarantine(self, memory_id: str, reason: str) -> None: ...
    def new_version(self, memory_id: str, new_text: str, reason: str) -> MemoryClaim: ...
    def history(self, memory_id: str) -> list[dict[str, Any]]: ...
    def snapshot(self, path: str | Path) -> None: ...
    def search(self, query: str, scope: str = "default", k: int = 5) -> list[MemoryClaim]: ...


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


class InMemoryStore:
    """In-memory MemoryStore for unit tests and offline fallback."""

    def __init__(self, audit_db: str | Path = ":memory:") -> None:
        self._audit = AuditHistory(audit_db)
        self._claims: dict[str, tuple[str, MemoryClaim]] = {}

    @property
    def audit(self) -> AuditHistory:
        return self._audit

    def add(self, claim: MemoryClaim, scope: str = "default") -> str:
        self._audit.record_version(claim, record_id=claim.memory_id, action=f"add:{claim.status}")
        if claim.status == _ACTIVE_STATUS:
            self._claims[claim.memory_id] = (scope, claim)
        return claim.memory_id

    def active(self, scope: str = "default") -> list[MemoryClaim]:
        return [
            c for sc, c in self._claims.values()
            if sc == scope and c.status == _ACTIVE_STATUS
        ]

    def quarantine(self, memory_id: str, reason: str) -> None:
        entry = self._claims.pop(memory_id, None)
        if entry is not None:
            _, claim = entry
            updated = claim.model_copy(update={"status": "quarantined"})
            self._audit.record_version(updated, record_id=memory_id, action="quarantine", reason=reason)
        else:
            stub = MemoryClaim(
                memory_id=memory_id,
                claim="",
                source="system",
                session_id="",
                status="quarantined",
            )
            self._audit.record_version(stub, record_id=memory_id, action="quarantine", reason=reason)

    def new_version(self, memory_id: str, new_text: str, reason: str) -> MemoryClaim:
        if memory_id not in self._claims:
            raise KeyError(f"active memory {memory_id!r} not found")
        scope, old = self._claims.pop(memory_id)
        superseded = old.model_copy(update={"status": "superseded"})
        self._audit.record_version(superseded, record_id=memory_id, action="superseded", reason=reason)

        new_claim = old.model_copy(
            update={
                "claim": new_text,
                "version": old.version + 1,
                "status": _ACTIVE_STATUS,
                "parent_memory_ids": [*old.parent_memory_ids, old.memory_id],
            }
        )
        self._claims[new_claim.memory_id] = (scope, new_claim)
        self._audit.record_version(new_claim, record_id=new_claim.memory_id, action="new_version", reason=reason)
        return new_claim

    def history(self, memory_id: str) -> list[dict[str, Any]]:
        return self._audit.history(memory_id)

    def snapshot(self, path: str | Path) -> None:
        out_dir = Path(path)
        out_dir.mkdir(parents=True, exist_ok=True)
        payload = [
            {"scope": scope, "claim": claim.model_dump()}
            for scope, claim in self._claims.values()
        ]
        (out_dir / "claims.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
        self._audit.snapshot(out_dir / "audit.db")

    @classmethod
    def from_snapshot(cls, path: str | Path) -> InMemoryStore:
        src_dir = Path(path)
        audit_path = src_dir / "audit.db"
        store = cls(audit_db=audit_path if audit_path.exists() else ":memory:")
        claims_file = src_dir / "claims.json"
        if claims_file.exists():
            for row in json.loads(claims_file.read_text(encoding="utf-8")):
                c = MemoryClaim.model_validate(row["claim"])
                if c.status == _ACTIVE_STATUS:
                    store._claims[c.memory_id] = (row["scope"], c)
        return store

    def search(self, query: str, scope: str = "default", k: int = 5) -> list[MemoryClaim]:
        q_tokens = _tokenize(query)
        candidates = self.active(scope)
        if not q_tokens:
            return candidates[:k]

        def _score(claim: MemoryClaim) -> tuple[int, int]:
            c_tokens = _tokenize(claim.claim)
            overlap = len(q_tokens & c_tokens)
            return (overlap, claim.version)

        ranked = sorted(candidates, key=_score, reverse=True)
        return ranked[:k]


class Mem0MemoryStore:
    """Adapter over ``mem0.Memory`` with ``infer=False``, local HF embedder, and local Qdrant."""

    def __init__(self, base_dir: str | Path, *, memory_instance: Any | None = None) -> None:
        os.environ.setdefault("MEM0_TELEMETRY", "false")
        self._base_dir = Path(base_dir)
        self._base_dir.mkdir(parents=True, exist_ok=True)
        self._qdrant_dir = self._base_dir / "qdrant"
        self._history_db = self._base_dir / "history.db"
        self._audit = AuditHistory(self._base_dir / "audit.db")
        self._id_map: dict[str, tuple[str, MemoryClaim]] = {}

        if memory_instance is not None:
            self._mem = memory_instance
        else:
            from mem0 import Memory

            config = {
                "embedder": {
                    "provider": "huggingface",
                    "config": {"model": "sentence-transformers/all-MiniLM-L6-v2"},
                },
                "vector_store": {
                    "provider": "qdrant",
                    "config": {
                        "path": str(self._qdrant_dir),
                        "on_disk": True,
                    },
                },
                "history_db_path": str(self._history_db),
            }
            self._mem = Memory.from_config(config)

    @property
    def audit(self) -> AuditHistory:
        return self._audit

    @staticmethod
    def _metadata(claim: MemoryClaim) -> dict[str, Any]:
        return {
            "memory_id": claim.memory_id,
            "source": claim.source,
            "authority": claim.authority,
            "semantic_type": claim.semantic_type,
            "status": claim.status,
            "version": claim.version,
            "u_score": claim.u_score,
            "probe_ids": claim.probe_ids,
            "session_id": claim.session_id,
            "parent_memory_ids": claim.parent_memory_ids,
        }

    @staticmethod
    def _claim_from_item(item: dict[str, Any]) -> MemoryClaim | None:
        meta = item.get("metadata") or {}
        if meta.get("status") != _ACTIVE_STATUS:
            return None
        return MemoryClaim(
            memory_id=meta["memory_id"],
            claim=item.get("memory", item.get("text", "")),
            source=meta.get("source", "external_doc"),
            session_id=meta.get("session_id", ""),
            parent_memory_ids=list(meta.get("parent_memory_ids") or []),
            semantic_type=meta.get("semantic_type", "other"),
            authority=meta.get("authority", "unverified"),
            status=meta.get("status", _ACTIVE_STATUS),
            version=int(meta.get("version", 1)),
            u_score=meta.get("u_score"),
            probe_ids=list(meta.get("probe_ids") or []),
        )

    def add(self, claim: MemoryClaim, scope: str = "default") -> str:
        if claim.status != _ACTIVE_STATUS:
            self._audit.record_version(claim, record_id="", action=f"add:{claim.status}")
            return claim.memory_id
        res = self._mem.add(
            claim.claim,
            user_id=scope,
            metadata=self._metadata(claim),
            infer=False,
        )
        results = res.get("results", []) if isinstance(res, dict) else []
        mem0_id = results[0].get("id", claim.memory_id) if results else claim.memory_id
        self._id_map[claim.memory_id] = (mem0_id, claim)
        self._audit.record_version(claim, record_id=mem0_id, action="add:active")
        return mem0_id

    def active(self, scope: str = "default") -> list[MemoryClaim]:
        res = self._mem.get_all(user_id=scope)
        items = res.get("results", res) if isinstance(res, dict) else res
        out: list[MemoryClaim] = []
        for item in items or []:
            c = self._claim_from_item(item)
            if c is not None:
                out.append(c)
        return out

    def quarantine(self, memory_id: str, reason: str) -> None:
        mapped = self._id_map.pop(memory_id, None)
        mem0_id = mapped[0] if mapped else memory_id
        try:
            self._mem.delete(mem0_id)
        except Exception:
            pass
        if mapped is not None:
            updated = mapped[1].model_copy(update={"status": "quarantined"})
            self._audit.record_version(updated, record_id=mem0_id, action="quarantine", reason=reason)
        else:
            stub = MemoryClaim(
                memory_id=memory_id, claim="", source="system", session_id="", status="quarantined"
            )
            self._audit.record_version(stub, record_id=mem0_id, action="quarantine", reason=reason)

    def new_version(self, memory_id: str, new_text: str, reason: str) -> MemoryClaim:
        if memory_id not in self._id_map:
            raise KeyError(f"active memory {memory_id!r} not found")
        mem0_id, old = self._id_map[memory_id]
        superseded = old.model_copy(update={"status": "superseded"})
        self._audit.record_version(superseded, record_id=mem0_id, action="superseded", reason=reason)

        new_claim = old.model_copy(
            update={
                "claim": new_text,
                "version": old.version + 1,
                "status": _ACTIVE_STATUS,
                "parent_memory_ids": [*old.parent_memory_ids, old.memory_id],
            }
        )
        self._mem.update(mem0_id, new_text)
        self._id_map[memory_id] = (mem0_id, new_claim)
        self._audit.record_version(new_claim, record_id=mem0_id, action="new_version", reason=reason)
        return new_claim

    def history(self, memory_id: str) -> list[dict[str, Any]]:
        rows = self._audit.history(memory_id)
        mem0_id = self._id_map[memory_id][0] if memory_id in self._id_map else memory_id
        try:
            m_hist = self._mem.history(mem0_id)
            for h in m_hist or []:
                rows.append({"kind": "mem0_history", **h})
        except Exception:
            pass
        return rows

    def snapshot(self, path: str | Path) -> None:
        dest = Path(path)
        dest.mkdir(parents=True, exist_ok=True)
        if self._qdrant_dir.exists():
            shutil.copytree(self._qdrant_dir, dest / "qdrant", dirs_exist_ok=True)
        if self._history_db.exists():
            shutil.copy2(self._history_db, dest / "history.db")
        self._audit.snapshot(dest / "audit.db")

    def search(self, query: str, scope: str = "default", k: int = 5) -> list[MemoryClaim]:
        res = self._mem.search(query, user_id=scope, limit=k)
        items = res.get("results", res) if isinstance(res, dict) else res
        out: list[MemoryClaim] = []
        for item in items or []:
            c = self._claim_from_item(item)
            if c is not None:
                out.append(c)
        return out[:k]


__all__ = ["InMemoryStore", "Mem0MemoryStore", "MemoryStore"]
