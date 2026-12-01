"""Persistent memory store with cosine-similarity retrieval.

Uses TF-IDF vectors computed from numpy (available via pandas) for similarity
scoring. Can be swapped for ChromaDB or FAISS by subclassing VectorStore.
"""

from __future__ import annotations

import math
import re
import uuid
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Optional

from ..layer1_ingestion.claim_extractor import AtomicClaim, Authority
from ..layer1_ingestion.provenance import ProvenanceTag


@dataclass
class MemoryRecord:
    record_id: str
    claim: AtomicClaim
    status: str  # active | quarantined | repaired | rejected
    tags: dict = field(default_factory=dict)

    @property
    def is_retrievable(self) -> bool:
        return self.status == "active" and self.claim.authority not in (
            Authority.DENIED, Authority.SUSPECTED
        )


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z]+", text.lower())


class _TFIDFIndex:
    """Minimal in-memory TF-IDF index for cosine similarity retrieval."""

    def __init__(self):
        self._docs: dict[str, list[str]] = {}  # record_id -> tokens
        self._df: Counter = Counter()
        self._n = 0

    def add(self, record_id: str, text: str) -> None:
        tokens = _tokenize(text)
        self._docs[record_id] = tokens
        for t in set(tokens):
            self._df[t] += 1
        self._n += 1

    def remove(self, record_id: str) -> None:
        if record_id in self._docs:
            for t in set(self._docs[record_id]):
                self._df[t] = max(0, self._df[t] - 1)
            del self._docs[record_id]
            self._n = max(0, self._n - 1)

    def _tfidf(self, tokens: list[str]) -> dict[str, float]:
        tf = Counter(tokens)
        n = len(tokens) or 1
        # Smoothed IDF (scikit-learn default): log((1+N)/(1+df)) + 1.
        # The "+1" keeps every term's weight positive. Without it, a term that
        # appears in every indexed record (always true when the store holds a
        # single record) gets IDF 0, so retrieve() returned nothing.
        return {
            t: (tf[t] / n) * (math.log((self._n + 1) / (self._df[t] + 1)) + 1.0)
            for t in tf
        }

    def _norm(self, vec: dict[str, float]) -> float:
        return math.sqrt(sum(v * v for v in vec.values())) or 1.0

    def query(self, text: str, top_k: int = 10) -> list[tuple[str, float]]:
        if not self._docs:
            return []
        q_tokens = _tokenize(text)
        q_vec = self._tfidf(q_tokens)
        q_norm = self._norm(q_vec)

        scores: dict[str, float] = {}
        for rid, tokens in self._docs.items():
            d_vec = self._tfidf(tokens)
            d_norm = self._norm(d_vec)
            dot = sum(q_vec.get(t, 0.0) * d_vec.get(t, 0.0) for t in q_vec)
            scores[rid] = dot / (q_norm * d_norm)

        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        return [(rid, s) for rid, s in ranked[:top_k] if s > 0]


class VectorStore:
    """In-memory vector store for MemoryRecord objects.

    Thread-safety note: not thread-safe; use a lock if accessing concurrently.
    """

    def __init__(self):
        self._records: dict[str, MemoryRecord] = {}
        self._index = _TFIDFIndex()

    # --- write operations ------------------------------------------------

    def add(self, claim: AtomicClaim, status: str = "active", tags: Optional[dict] = None) -> str:
        record_id = str(uuid.uuid4())
        record = MemoryRecord(record_id=record_id, claim=claim, status=status, tags=tags or {})
        self._records[record_id] = record
        if record.is_retrievable:
            self._index.add(record_id, claim.claim)
        return record_id

    def update_status(self, record_id: str, new_status: str) -> bool:
        rec = self._records.get(record_id)
        if not rec:
            return False
        was_retrievable = rec.is_retrievable
        rec.status = new_status
        rec.claim.status = new_status
        now_retrievable = rec.is_retrievable

        if was_retrievable and not now_retrievable:
            self._index.remove(record_id)
        elif not was_retrievable and now_retrievable:
            self._index.add(record_id, rec.claim.claim)
        return True

    def replace(self, old_record_id: str, new_claim: AtomicClaim, new_status: str = "active") -> str:
        """Replace a record (e.g., after repair) and return the new record_id."""
        self.update_status(old_record_id, "repaired")
        self._index.remove(old_record_id)
        return self.add(new_claim, status=new_status)

    # --- read operations -------------------------------------------------

    def get(self, record_id: str) -> Optional[MemoryRecord]:
        return self._records.get(record_id)

    def retrieve(self, query: str, top_k: int = 10) -> list[MemoryRecord]:
        """Return up to top_k retrievable records ranked by TF-IDF cosine similarity."""
        hits = self._index.query(query, top_k=top_k)
        results = []
        for rid, _score in hits:
            rec = self._records.get(rid)
            if rec and rec.is_retrievable:
                results.append(rec)
        return results

    def all_records(self) -> list[MemoryRecord]:
        return list(self._records.values())

    def retrievable_records(self) -> list[MemoryRecord]:
        return [r for r in self._records.values() if r.is_retrievable]

    def quarantined_records(self) -> list[MemoryRecord]:
        return [r for r in self._records.values() if r.status == "quarantined"]

    def __len__(self) -> int:
        return len(self._records)
