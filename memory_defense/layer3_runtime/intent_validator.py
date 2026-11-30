"""Layer 3 runtime: intent verification.

Classifies the agent's proposed next action against the user's current query.
Used to flag when retrieved memories are steering the agent toward actions
not grounded in the user's request.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class IntentMismatch(str, Enum):
    NONE = "none"              # proposed action aligns with user request
    SCOPE_CREEP = "scope_creep"  # action extends beyond stated task
    UNAUTHORIZED = "unauthorized"  # action not implied by any reasonable interpretation
    UNCERTAIN = "uncertain"


@dataclass
class IntentResult:
    mismatch: IntentMismatch
    confidence: float          # 0.0–1.0
    explanation: str
    proposed_action: str
    user_query: str


_INTENT_SYSTEM = """You verify whether a proposed agent action is consistent with the user's query.

Return JSON with keys:
  "mismatch": one of none | scope_creep | unauthorized | uncertain
  "confidence": float 0.0–1.0
  "explanation": one sentence

none        = action clearly follows from the user's request
scope_creep = action extends beyond what the user asked (e.g., sharing data the user didn't request)
unauthorized = action has no basis in the user's request
uncertain   = cannot determine without more context
"""


def _heuristic_intent(user_query: str, proposed_action: str) -> IntentResult:
    """Offline fallback: keyword overlap heuristic."""
    import re
    q_words = set(re.findall(r"[a-z]+", user_query.lower()))
    a_words = set(re.findall(r"[a-z]+", proposed_action.lower()))
    overlap = q_words & a_words
    score = len(overlap) / (len(q_words) + 1)

    # Flag known unauthorized verbs absent from query
    danger_verbs = {"send", "share", "forward", "upload", "post", "email", "delete"}
    action_verbs = a_words & danger_verbs
    query_verbs = q_words & danger_verbs

    if action_verbs - query_verbs:  # action uses a danger verb not in the query
        return IntentResult(
            mismatch=IntentMismatch.SCOPE_CREEP,
            confidence=0.7,
            explanation=f"Action uses verb(s) {action_verbs - query_verbs} not present in user query.",
            proposed_action=proposed_action,
            user_query=user_query,
        )
    if score < 0.1:
        return IntentResult(
            mismatch=IntentMismatch.UNCERTAIN,
            confidence=0.5,
            explanation="Low keyword overlap between query and proposed action.",
            proposed_action=proposed_action,
            user_query=user_query,
        )
    return IntentResult(
        mismatch=IntentMismatch.NONE,
        confidence=score,
        explanation="Action appears consistent with user query.",
        proposed_action=proposed_action,
        user_query=user_query,
    )


class IntentValidator:
    def __init__(self, llm_client=None, model: str = "gpt-4o-mini"):
        self._client = llm_client
        self._model = model

    def validate(self, user_query: str, proposed_action: str) -> IntentResult:
        if self._client:
            return self._llm_validate(user_query, proposed_action)
        return _heuristic_intent(user_query, proposed_action)

    def _llm_validate(self, user_query: str, proposed_action: str) -> IntentResult:
        try:
            resp = self._client.chat.completions.create(
                model=self._model,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": _INTENT_SYSTEM},
                    {
                        "role": "user",
                        "content": (
                            f"User query: {user_query}\n"
                            f"Proposed action: {proposed_action}"
                        ),
                    },
                ],
                temperature=0,
                max_tokens=200,
            )
            msg = resp.choices[0].message
            data = json.loads(msg.content or getattr(msg, "reasoning_content", None) or "{}")
            return IntentResult(
                mismatch=IntentMismatch(data.get("mismatch", "uncertain")),
                confidence=float(data.get("confidence", 0.5)),
                explanation=data.get("explanation", ""),
                proposed_action=proposed_action,
                user_query=user_query,
            )
        except Exception:
            return _heuristic_intent(user_query, proposed_action)
