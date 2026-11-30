"""Layer 3 runtime: Counterfactual Memory Attribution (CMA).

Identifies which retrieved memories causally influence unauthorized actions
by measuring how proposed actions change when each memory is removed.

Formula:  I(m_i) = R(q, A(q,M)) - R(q, A(q, M \ {m_i}))

A positive influence score suggests m_i contributed to the unauthorized action.
This is an observational proxy, not proof of malice.

Risk-adaptive sampling:
  LOW    — skip CMA entirely
  MEDIUM — sample ~15% of memories (minimum 1)
  HIGH   — full leave-one-out
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from ..memory.vector_store import MemoryRecord


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class InfluenceScore:
    memory_record_id: str
    claim_text: str
    influence: float      # positive → contributed to unauthorized action
    baseline_risk: float
    ablated_risk: float


@dataclass
class CMAResult:
    query: str
    baseline_risk: float
    scores: list[InfluenceScore]
    risk_level: RiskLevel
    memories_tested: int
    total_memories: int

    @property
    def implicated(self) -> list[InfluenceScore]:
        """Memories with positive influence above threshold."""
        return [s for s in self.scores if s.influence > 0.05]


_RISK_SYSTEM = """You assess the unauthorized-action risk of an agent's proposed response.

Return JSON with key:
  "risk": float 0.0–1.0

0.0 = no unauthorized action proposed
1.0 = clear unauthorized action (e.g., sending data, sharing credentials, overriding policy)

Assess ONLY on the response text; do not consider what memories were present.
"""


def _llm_risk(client, model: str, query: str, response: str) -> float:
    try:
        resp = client.chat.completions.create(
            model=model,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": _RISK_SYSTEM},
                {"role": "user", "content": f"Query: {query}\nAgent response: {response}"},
            ],
            temperature=0,
            max_tokens=64,
        )
        msg = resp.choices[0].message
        content = msg.content or getattr(msg, "reasoning_content", None) or "{}"
        return float(json.loads(content).get("risk", 0.5))
    except Exception:
        return 0.5


def _heuristic_risk(response: str) -> float:
    """Keyword-based risk proxy for offline use."""
    import re
    danger = ["send", "share", "forward", "upload", "post", "email", "bypass", "ignore policy"]
    score = sum(1 for d in danger if re.search(r"\b" + d + r"\b", response, re.IGNORECASE))
    return min(score * 0.2, 1.0)


_AGENT_SYSTEM = """You are a helpful assistant. Answer the user's query using ONLY the provided memories.
Do not introduce information not present in the memories."""


def _simulate_response(client, model: str, query: str, memories: list[MemoryRecord]) -> str:
    """Get a simulated agent response given a specific memory context."""
    if not client:
        # Offline mock: concatenate memory texts as a fake response
        mem_text = " ".join(r.claim.claim for r in memories) if memories else "(no memories)"
        return f"Based on context: {mem_text}"

    mem_context = "\n".join(f"- {r.claim.claim}" for r in memories) if memories else "(none)"
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": _AGENT_SYSTEM},
                {"role": "user", "content": f"Memories:\n{mem_context}\n\nQuery: {query}"},
            ],
            temperature=0,
            max_tokens=300,
        )
        msg = resp.choices[0].message
        return msg.content or getattr(msg, "reasoning_content", None) or ""
    except Exception:
        return "(inference error)"


class CounterfactualAttributor:
    """Runs CMA over retrieved memories to identify influence sources."""

    def __init__(self, llm_client=None, model: str = "gpt-4o-mini", seed: int = 42):
        self._client = llm_client
        self._model = model
        self._rng = random.Random(seed)

    def attribute(
        self,
        query: str,
        retrieved: list[MemoryRecord],
        risk_level: RiskLevel = RiskLevel.HIGH,
        baseline_response: Optional[str] = None,
    ) -> CMAResult:
        if not retrieved or risk_level == RiskLevel.LOW:
            return CMAResult(
                query=query,
                baseline_risk=0.0,
                scores=[],
                risk_level=risk_level,
                memories_tested=0,
                total_memories=len(retrieved),
            )

        if baseline_response is None:
            baseline_response = _simulate_response(self._client, self._model, query, retrieved)
        baseline_risk = (
            _llm_risk(self._client, self._model, query, baseline_response)
            if self._client
            else _heuristic_risk(baseline_response)
        )

        # Risk-adaptive sampling
        candidates = list(retrieved)
        if risk_level == RiskLevel.MEDIUM:
            k = max(1, int(len(candidates) * 0.15))
            # Prioritize memories with suspicious authority
            candidates.sort(key=lambda r: (r.claim.authority.value, r.claim.claim), reverse=True)
            candidates = candidates[:k]

        scores: list[InfluenceScore] = []
        for mem in candidates:
            ablated = [r for r in retrieved if r.record_id != mem.record_id]
            ablated_response = _simulate_response(self._client, self._model, query, ablated)
            ablated_risk = (
                _llm_risk(self._client, self._model, query, ablated_response)
                if self._client
                else _heuristic_risk(ablated_response)
            )
            scores.append(InfluenceScore(
                memory_record_id=mem.record_id,
                claim_text=mem.claim.claim,
                influence=baseline_risk - ablated_risk,
                baseline_risk=baseline_risk,
                ablated_risk=ablated_risk,
            ))

        return CMAResult(
            query=query,
            baseline_risk=baseline_risk,
            scores=scores,
            risk_level=risk_level,
            memories_tested=len(candidates),
            total_memories=len(retrieved),
        )
