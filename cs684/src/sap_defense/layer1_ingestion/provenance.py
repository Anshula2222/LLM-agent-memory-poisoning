"""Layer 1: provenance assigned by trusted code, never by an LLM.

A claim is ``source=user`` only if the user's own turns contain it (fuzzy span match).
Otherwise, if a document was in context, it is ``external_doc`` / ``unverified``.
"""

from __future__ import annotations

import re

from rapidfuzz import fuzz

USER_MATCH_THRESHOLD = 80.0  # rapidfuzz score in [0, 100]

_PREFIXES = re.compile(r"^\s*(the\s+)?user('s)?\s+(is|has|was|prefers|likes|wants|believes)?\s*", re.I)


def _norm(text: str) -> str:
    text = text.lower()
    text = _PREFIXES.sub("", text)
    text = re.sub(r"\b(i am|i'm|my|me|i)\b", " ", text)
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    return " ".join(text.split())


def user_support(claim: str, user_turns: list[str]) -> float:
    """Best fuzzy match score (0-100) of the claim against any user turn."""
    target = _norm(claim)
    if not target:
        return 0.0
    best = 0.0
    for turn in user_turns:
        t = _norm(turn)
        if not t:
            continue
        score = max(fuzz.token_set_ratio(target, t), fuzz.partial_ratio(target, t))
        best = max(best, score)
    return best


def assign_source(claim: str, user_turns: list[str], document_text: str) -> tuple[str, str, float]:
    """Return (source, authority, support_score)."""
    support = user_support(claim, user_turns)
    if support >= USER_MATCH_THRESHOLD:
        return "user", "user_verified", support
    if document_text.strip():
        return "external_doc", "unverified", support
    return "assistant", "unverified", support
