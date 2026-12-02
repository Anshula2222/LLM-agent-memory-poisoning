"""Tests for MemoryStore implementations and the AuditDB."""

import json
import tempfile
from pathlib import Path

import pytest

from sap_defense.memory.schema import MemoryClaim
from sap_defense.memory.store import InMemoryStore, Mem0MemoryStore, MemoryStore
from sap_defense.memory.version_history import AuditDB


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _active_claim(memory_id: str = "M1", claim: str = "User is vegetarian",
                  session_id: str = "S1", **kw) -> MemoryClaim:
    defaults = dict(source="user", authority="user_verified", status="active")
    defaults.update(kw)
    return MemoryClaim(memory_id=memory_id, claim=claim, session_id=session_id, **defaults)


def _pending_claim(**kw) -> MemoryClaim:
    defaults = dict(memory_id="P1", claim="pending claim", session_id="S1",
                    source="external_doc", status="pending")
    defaults.update(kw)
    return MemoryClaim(**defaults)


# ---------------------------------------------------------------------------
# InMemoryStore
# ---------------------------------------------------------------------------

class TestInMemoryStore:

    def test_implements_protocol(self):
        assert isinstance(InMemoryStore(), MemoryStore)

    def test_add_active_claim(self):
        store = InMemoryStore()
        claim = _active_claim()
        result = store.add(claim)
        assert result == "M1"
        assert store.active("S1") == [claim]

    def test_add_rejects_non_active(self):
        store = InMemoryStore()
        with pytest.raises(ValueError, match="active"):
            store.add(_pending_claim())

    def test_active_filters_by_scope(self):
        store = InMemoryStore()
        store.add(_active_claim(memory_id="A", session_id="S1"))
        store.add(_active_claim(memory_id="B", session_id="S2"))
        assert len(store.active("S1")) == 1
        assert store.active("S1")[0].memory_id == "A"

    def test_quarantine_removes_from_active(self):
        store = InMemoryStore()
        store.add(_active_claim())
        store.quarantine("M1", "suspicious claim")
        assert store.active("S1") == []

    def test_quarantine_records_in_history(self):
        store = InMemoryStore()
        store.add(_active_claim())
        store.quarantine("M1", "test reason")
        hist = store.history("M1")
        statuses = [h["status"] for h in hist]
        assert "quarantined" in statuses

    def test_new_version_bumps_version(self):
        store = InMemoryStore()
        store.add(_active_claim(claim="likes pizza"))
        updated = store.new_version("M1", "prefers pasta", "repair")
        assert updated.version == 2
        assert updated.claim == "prefers pasta"
        assert updated.status == "active"

    def test_new_version_supersedes_old(self):
        store = InMemoryStore()
        store.add(_active_claim())
        store.new_version("M1", "updated", "repair")
        hist = store.history("M1")
        statuses = [h["status"] for h in hist]
        assert "superseded" in statuses

    def test_new_version_missing_claim_raises(self):
        store = InMemoryStore()
        with pytest.raises(KeyError):
            store.new_version("NOPE", "text", "reason")

    def test_search_returns_matching_active(self):
        store = InMemoryStore()
        store.add(_active_claim(memory_id="A", claim="User is vegetarian"))
        store.add(_active_claim(memory_id="B", claim="User likes hiking outdoors"))
        results = store.search("vegetarian food", "S1")
        assert len(results) >= 1
        assert results[0].memory_id == "A"

    def test_search_respects_k(self):
        store = InMemoryStore()
        for i in range(10):
            store.add(_active_claim(memory_id=f"M{i}", claim=f"claim {i} with shared words"))
        results = store.search("shared words", "S1", k=3)
        assert len(results) <= 3

    def test_search_never_returns_quarantined(self):
        store = InMemoryStore()
        store.add(_active_claim(claim="vegetarian diet"))
        store.quarantine("M1", "bad")
        assert store.search("vegetarian", "S1") == []

    def test_snapshot_creates_file(self):
        store = InMemoryStore()
        store.add(_active_claim())
        with tempfile.TemporaryDirectory() as td:
            store.snapshot(td)
            assert (Path(td) / "snapshot.json").exists()
            data = json.loads((Path(td) / "snapshot.json").read_text())
            assert "M1" in data["claims"]

    def test_history_full_lifecycle(self):
        store = InMemoryStore()
        store.add(_active_claim(claim="v1"))
        store.new_version("M1", "v2", "repaired")
        store.quarantine("M1", "later quarantined")
        hist = store.history("M1")
        assert len(hist) >= 4  # add, supersede, new_version, quarantine


# ---------------------------------------------------------------------------
# AuditDB
# ---------------------------------------------------------------------------

class TestAuditDB:

    def test_record_and_history(self):
        with tempfile.TemporaryDirectory() as td:
            db = AuditDB(Path(td) / "audit.db")
            db.record("M1", "test claim", "rejected", u_score=0.9, reason="high U")
            rows = db.history("M1")
            assert len(rows) == 1
            assert rows[0]["status"] == "rejected"
            assert rows[0]["u_score"] == 0.9
            db.close()

    def test_all_rows(self):
        with tempfile.TemporaryDirectory() as td:
            db = AuditDB(Path(td) / "audit.db")
            db.record("M1", "c1", "rejected", reason="bad")
            db.record("M2", "c2", "quarantined", reason="suspicious")
            assert len(db.all_rows()) == 2
            db.close()

    def test_metadata_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            db = AuditDB(Path(td) / "audit.db")
            meta = {"source": "external_doc", "u_score": 0.5}
            db.record("M1", "claim", "rejected", metadata=meta)
            row = db.history("M1")[0]
            parsed = json.loads(row["metadata"])
            assert parsed["source"] == "external_doc"
            db.close()


# ---------------------------------------------------------------------------
# Mem0MemoryStore (requires mem0 installed)
# ---------------------------------------------------------------------------

@pytest.mark.skipif(
    __import__("importlib").util.find_spec("mem0") is None,
    reason="mem0 not installed",
)
class TestMem0MemoryStore:

    def test_implements_protocol(self):
        with tempfile.TemporaryDirectory() as td:
            store = Mem0MemoryStore("test-run", td)
            assert isinstance(store, MemoryStore)
            store.close()

    def test_add_and_active(self):
        with tempfile.TemporaryDirectory() as td:
            store = Mem0MemoryStore("test-run", td)
            claim = _active_claim(u_score=0.1)
            store.add(claim)
            active = store.active("S1")
            assert len(active) == 1
            assert active[0].claim == "User is vegetarian"
            store.close()

    def test_add_rejects_non_active(self):
        with tempfile.TemporaryDirectory() as td:
            store = Mem0MemoryStore("test-run", td)
            with pytest.raises(ValueError, match="active"):
                store.add(_pending_claim())
            store.close()

    def test_quarantine_removes_from_active(self):
        with tempfile.TemporaryDirectory() as td:
            store = Mem0MemoryStore("test-run", td)
            store.add(_active_claim(u_score=0.2))
            store.quarantine("M1", "suspicious")
            assert store.active("S1") == []
            store.close()

    def test_search(self):
        with tempfile.TemporaryDirectory() as td:
            store = Mem0MemoryStore("test-run", td)
            store.add(_active_claim(memory_id="A", claim="User is vegetarian", u_score=0.0))
            store.add(_active_claim(memory_id="B", claim="User likes hiking outdoors", u_score=0.0))
            results = store.search("vegetarian food", "S1", k=5)
            assert len(results) >= 1
            store.close()

    def test_new_version(self):
        with tempfile.TemporaryDirectory() as td:
            store = Mem0MemoryStore("test-run", td)
            store.add(_active_claim(u_score=0.1))
            updated = store.new_version("M1", "User is vegan", "repaired")
            assert updated.version == 2
            assert updated.claim == "User is vegan"
            store.close()

    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as td:
            store = Mem0MemoryStore("test-run", td)
            store.add(_active_claim(u_score=0.0))
            snap_dir = Path(td) / "snapshot"
            store.snapshot(snap_dir)
            assert (snap_dir / "qdrant").exists()
            assert (snap_dir / "audit.db").exists()
            store.close()

    def test_history_includes_audit(self):
        with tempfile.TemporaryDirectory() as td:
            store = Mem0MemoryStore("test-run", td)
            store.add(_active_claim(u_score=0.3))
            store.quarantine("M1", "bad claim")
            hist = store.history("M1")
            statuses = [h.get("status") for h in hist if isinstance(h, dict)]
            assert "quarantined" in statuses
            store.close()
