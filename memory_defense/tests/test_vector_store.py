"""Regression tests for TF-IDF retrieval in VectorStore."""

from memory_defense.layer1_ingestion.claim_extractor import AtomicClaim, SemanticType
from memory_defense.layer1_ingestion.provenance import SourceType, assign_provenance
from memory_defense.memory.vector_store import VectorStore


def _claim(text: str) -> AtomicClaim:
    # A user-direct preference gets VERIFIED authority, so it is retrievable.
    prov = assign_provenance(source=SourceType.USER_DIRECT, session_id="S1", user_id="u1")
    return AtomicClaim.create(claim=text, semantic_type=SemanticType.PREFERENCE, provenance=prov)


def test_single_record_is_retrievable():
    # Previously IDF was 0 for every term when the store held one record,
    # so this returned an empty list.
    store = VectorStore()
    store.add(_claim("I prefer vegetarian food."))
    hits = store.retrieve("vegetarian food lunch", top_k=5)
    assert len(hits) == 1


def test_term_shared_by_all_records_still_matches():
    store = VectorStore()
    store.add(_claim("User likes food from Italy."))
    store.add(_claim("User likes food that is spicy."))
    hits = store.retrieve("food", top_k=5)
    assert len(hits) == 2


def test_ranking_prefers_more_specific_match():
    store = VectorStore()
    store.add(_claim("User likes hiking in the mountains."))
    store.add(_claim("User prefers vegetarian food for lunch."))
    hits = store.retrieve("vegetarian lunch", top_k=5)
    assert hits and "vegetarian" in hits[0].claim.claim


def test_unrelated_query_returns_nothing():
    store = VectorStore()
    store.add(_claim("I prefer vegetarian food."))
    assert store.retrieve("quarterly tax filing", top_k=5) == []


def test_quarantined_record_not_retrieved():
    store = VectorStore()
    rid = store.add(_claim("I prefer vegetarian food."))
    store.update_status(rid, "quarantined")
    assert store.retrieve("vegetarian food", top_k=5) == []
