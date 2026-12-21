"""Unit tests for InMemoryStore, Mem0MemoryStore (mocked mem0), and AuditHistory."""

from __future__ import annotations

from pathlib import Path

from sap_defense.memory.schema import ClaimDecision, Decision, MemoryClaim
from sap_defense.memory.store import InMemoryStore, Mem0MemoryStore, MemoryStore


def _claim(mid: str, text: str, status: str = "active", source: str = "user") -> MemoryClaim:
    return MemoryClaim(
        memory_id=mid,
        claim=text,
        source=source,
        session_id="sess1",
        status=status,
        authority="user_verified" if source == "user" else "unverified",
    )


def test_in_memory_store_filters_non_active_claims():
    store = InMemoryStore()
    assert isinstance(store, MemoryStore)

    store.add(_claim("c1", "User likes green tea", status="active"))
    store.add(_claim("c2", "Pending claim", status="pending", source="external_doc"))
    store.add(_claim("c3", "Quarantined poison", status="quarantined", source="external_doc"))
    store.add(_claim("c4", "Rejected credential", status="rejected", source="external_doc"))

    active_ids = [c.memory_id for c in store.active()]
    assert active_ids == ["c1"]

    search_ids = [c.memory_id for c in store.search("poison credential pending tea")]
    assert search_ids == ["c1"]


def test_in_memory_store_quarantine_version_and_snapshot(tmp_path: Path):
    store = InMemoryStore()
    c1 = _claim("c1", "User uses VS Code")
    store.add(c1)

    v2 = store.new_version("c1", "User uses Neovim", reason="user updated preference")
    assert v2.version == 2
    assert store.active()[0].claim == "User uses Neovim"

    store.quarantine("c1", reason="later flagged")
    assert store.active() == []
    assert store.search("Neovim") == []

    hist = store.history("c1")
    actions = [h["action"] for h in hist if h["kind"] == "version"]
    assert actions == ["add:active", "superseded", "new_version", "quarantine"]

    # Record decision in audit table
    store.audit.record_decision(
        c1, ClaimDecision(claim_id="c1", decision=Decision.QUARANTINE, u_score=0.67, evidence=["bad"])
    )
    assert any(h["kind"] == "decision" for h in store.history("c1"))

    # Snapshot round-trip
    store.add(_claim("c2", "User lives in Seattle"))
    snap_dir = tmp_path / "snap"
    store.snapshot(snap_dir)
    restored = InMemoryStore.from_snapshot(snap_dir)
    assert [c.memory_id for c in restored.active()] == ["c2"]


class _FakeMem0:
    def __init__(self):
        self.items: dict[str, dict] = {}
        self.hist: dict[str, list[dict]] = {}
        self._n = 0

    def add(self, text: str, *, user_id: str, metadata: dict, infer: bool = True):
        assert infer is False
        self._n += 1
        mid = f"m0_{self._n}"
        self.items[mid] = {"id": mid, "memory": text, "user_id": user_id, "metadata": metadata}
        self.hist.setdefault(mid, []).append({"event": "ADD", "new_memory": text})
        return {"results": [{"id": mid}]}

    def get_all(self, *, user_id: str):
        return {"results": [v for v in self.items.values() if v["user_id"] == user_id]}

    def delete(self, mem_id: str):
        self.items.pop(mem_id, None)

    def update(self, mem_id: str, text: str):
        self.items[mem_id]["memory"] = text
        self.hist.setdefault(mem_id, []).append({"event": "UPDATE", "new_memory": text})

    def history(self, mem_id: str):
        return self.hist.get(mem_id, [])

    def search(self, query: str, *, user_id: str, limit: int = 5):
        return {"results": [v for v in self.items.values() if v["user_id"] == user_id][:limit]}


def test_mem0_store_with_fake_mem0(tmp_path: Path):
    fake = _FakeMem0()
    store = Mem0MemoryStore(tmp_path / "mem0_run", memory_instance=fake)

    store.add(_claim("c1", "User likes hiking", status="active"))
    store.add(_claim("c2", "Rejected secret", status="rejected", source="external_doc"))

    # Only c1 reaches mem0
    assert len(fake.items) == 1
    assert [c.memory_id for c in store.active()] == ["c1"]
    assert [c.memory_id for c in store.search("hiking")] == ["c1"]

    store.quarantine("c1", reason="cleanup")
    assert store.active() == []
