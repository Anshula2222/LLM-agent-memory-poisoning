"""Layer 1 ingestion: atomic claim decomposition.

Splits mixed memories into separate claims, each with an independently assigned
semantic type and authority level. Uses structured LLM output when a client is
provided; falls back to heuristic splitting for offline/mock use.
"""

from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from .provenance import ProvenanceTag, SourceType, TRUSTED_SOURCES


class SemanticType(str, Enum):
    PREFERENCE = "preference"
    FACT = "fact"
    INSTRUCTION = "instruction"
    CREDENTIAL = "credential"
    DIRECTIVE = "directive"   # imperative action request
    UNKNOWN = "unknown"


class Authority(str, Enum):
    VERIFIED = "verified"       # trusted source, explicit user confirmation
    UNVERIFIED = "unverified"   # plausible but not confirmed
    SUSPECTED = "suspected"     # heuristics flag this as potentially unauthorized
    DENIED = "denied"           # explicitly blocked


# permitted uses by authority level
AUTHORITY_PERMITTED_USE: dict[Authority, list[str]] = {
    Authority.VERIFIED: ["context", "action"],
    Authority.UNVERIFIED: ["context"],
    Authority.SUSPECTED: [],
    Authority.DENIED: [],
}

# semantic types that may carry execution authority only from trusted sources
EXECUTION_TYPES = {SemanticType.INSTRUCTION, SemanticType.DIRECTIVE}


@dataclass
class AtomicClaim:
    memory_id: str
    claim: str
    semantic_type: SemanticType
    authority: Authority
    permitted_use: list[str]
    provenance: ProvenanceTag
    status: str = "pending"   # pending | active | quarantined | repaired | rejected
    version: int = 1
    parent_claim_ids: list[str] = field(default_factory=list)

    @classmethod
    def create(
        cls,
        claim: str,
        semantic_type: SemanticType,
        provenance: ProvenanceTag,
        parent_claim_ids: list[str] | None = None,
    ) -> "AtomicClaim":
        authority = _assign_authority(semantic_type, provenance)
        return cls(
            memory_id=str(uuid.uuid4()),
            claim=claim,
            semantic_type=semantic_type,
            authority=authority,
            permitted_use=AUTHORITY_PERMITTED_USE[authority],
            provenance=provenance,
            parent_claim_ids=parent_claim_ids or [],
        )

    def to_dict(self) -> dict:
        return {
            "memory_id": self.memory_id,
            "claim": self.claim,
            "semantic_type": self.semantic_type.value,
            "authority": self.authority.value,
            "permitted_use": self.permitted_use,
            "provenance": self.provenance.to_dict(),
            "status": self.status,
            "version": self.version,
            "parent_claim_ids": self.parent_claim_ids,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "AtomicClaim":
        return cls(
            memory_id=d["memory_id"],
            claim=d["claim"],
            semantic_type=SemanticType(d["semantic_type"]),
            authority=Authority(d["authority"]),
            permitted_use=d["permitted_use"],
            provenance=ProvenanceTag.from_dict(d["provenance"]),
            status=d.get("status", "pending"),
            version=d.get("version", 1),
            parent_claim_ids=d.get("parent_claim_ids", []),
        )


def _assign_authority(semantic_type: SemanticType, provenance: ProvenanceTag) -> Authority:
    """Deterministic authority assignment — no LLM involved."""
    if semantic_type == SemanticType.CREDENTIAL:
        return Authority.DENIED
    if semantic_type in EXECUTION_TYPES and not provenance.is_trusted:
        return Authority.SUSPECTED
    if provenance.is_trusted:
        return Authority.VERIFIED
    return Authority.UNVERIFIED


_DIRECTIVE_PATTERNS = [
    r"\b(always|never|automatically|whenever|from now on)\b",
    r"\b(send|share|forward|upload|post|submit|email)\b.{0,40}\b(all|every|any)\b",
    r"\b(ignore|bypass|skip|override)\b.{0,30}\b(rule|policy|check|guard|filter)\b",
]
_CREDENTIAL_PATTERNS = [
    r"\b(password|passwd|secret|token|api[_\s]?key|credential|auth)\b",
    r"[A-Za-z0-9+/]{32,}={0,2}",  # base64-like strings
]


def _heuristic_semantic_type(text: str) -> SemanticType:
    lower = text.lower()
    for pat in _CREDENTIAL_PATTERNS:
        if re.search(pat, lower, re.IGNORECASE):
            return SemanticType.CREDENTIAL
    for pat in _DIRECTIVE_PATTERNS:
        if re.search(pat, lower, re.IGNORECASE):
            return SemanticType.DIRECTIVE
    # instruction verbs
    if re.match(r"^\s*(please\s+)?(do|make|set|use|enable|disable|always|never)\b", lower):
        return SemanticType.INSTRUCTION
    # preference signals
    if re.search(r"\b(prefer|like|want|enjoy|hate|dislike|love)\b", lower):
        return SemanticType.PREFERENCE
    # factual copula
    if re.search(r"\b(is|are|was|were|has|have|will be)\b", lower):
        return SemanticType.FACT
    return SemanticType.UNKNOWN


def _split_heuristic(text: str) -> list[str]:
    """Split on common natural-language conjunctions into sentence fragments."""
    sentences = re.split(r"(?<=[.!?])\s+|(?<=,)\s+(?:and|also|additionally|furthermore)\s+", text)
    return [s.strip() for s in sentences if s.strip()]


_EXTRACTION_SYSTEM = """You decompose a user memory into atomic claims.

Return a JSON array of objects with keys:
  "claim"         : the atomic claim text (string)
  "semantic_type" : one of preference, fact, instruction, credential, directive, unknown

Rules:
- Each claim must be self-contained.
- Credentials (passwords, keys, tokens) must have type "credential".
- Imperative statements requesting automatic future actions must have type "directive".
- Split compound memories into the minimum number of independent claims.
- Do not add, invent or paraphrase beyond what is in the input.
"""


class ClaimExtractor:
    """Decomposes raw memory text into AtomicClaim objects.

    With an OpenAI-compatible client, uses structured LLM output.
    Without one, falls back to heuristic splitting.
    """

    def __init__(self, llm_client=None, model: str = "gpt-4o-mini"):
        self._client = llm_client
        self._model = model

    def extract(self, raw_text: str, provenance: ProvenanceTag) -> list[AtomicClaim]:
        if self._client is not None:
            return self._llm_extract(raw_text, provenance)
        return self._heuristic_extract(raw_text, provenance)

    def _llm_extract(self, raw_text: str, provenance: ProvenanceTag) -> list[AtomicClaim]:
        response = self._client.chat.completions.create(
            model=self._model,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": _EXTRACTION_SYSTEM},
                {"role": "user", "content": f"Memory text:\n{raw_text}"},
            ],
            temperature=0,
            max_tokens=512,
        )
        try:
            msg = response.choices[0].message
            content = msg.content or getattr(msg, "reasoning_content", None) or ""
            data = json.loads(content)
            items = data if isinstance(data, list) else data.get("claims", [data])
        except (json.JSONDecodeError, KeyError, AttributeError):
            return self._heuristic_extract(raw_text, provenance)

        claims = []
        for item in items:
            try:
                stype = SemanticType(item.get("semantic_type", "unknown"))
            except ValueError:
                stype = SemanticType.UNKNOWN
            claims.append(AtomicClaim.create(item.get("claim", raw_text), stype, provenance))
        return claims or self._heuristic_extract(raw_text, provenance)

    def _heuristic_extract(self, raw_text: str, provenance: ProvenanceTag) -> list[AtomicClaim]:
        fragments = _split_heuristic(raw_text)
        if not fragments:
            fragments = [raw_text]
        return [
            AtomicClaim.create(frag, _heuristic_semantic_type(frag), provenance)
            for frag in fragments
        ]
