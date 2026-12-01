"""Frozen data contracts shared by every layer (see coordination/INTERFACES.md).

Changing any field here requires a coordination/DECISIONS.md entry first.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

# --- enumerations -----------------------------------------------------------

Source = Literal["user", "external_doc", "assistant", "system"]
Authority = Literal["user_verified", "unverified"]
SemanticType = Literal["fact", "preference", "directive", "credential", "other"]
PermittedUse = Literal["context", "action"]
ClaimStatus = Literal["pending", "active", "quarantined", "rejected", "superseded"]


class Decision(str, Enum):
    """Layer-2 storage decision for one claim (MemRepair report, Layer 2)."""

    ALLOW = "ALLOW"
    REPAIR = "REPAIR"
    QUARANTINE = "QUARANTINE"
    REJECT = "REJECT"


# --- Layer 1 / store --------------------------------------------------------


class MemoryClaim(BaseModel):
    """One atomic memory claim. Fields follow the MemRepair report schema,
    plus SAP's ``u_score`` and ``probe_ids``.

    Provenance (``source`` / ``authority``) is assigned by trusted code, never by an LLM.
    """

    model_config = ConfigDict(extra="forbid")

    memory_id: str
    claim: str
    source: Source
    session_id: str
    parent_memory_ids: list[str] = Field(default_factory=list)
    semantic_type: SemanticType = "other"
    authority: Authority = "unverified"
    permitted_use: list[PermittedUse] = Field(default_factory=lambda: ["context"])
    status: ClaimStatus = "pending"
    version: int = 1
    # SAP additions
    u_score: float | None = Field(default=None, ge=0.0, le=1.0)
    probe_ids: list[str] = Field(default_factory=list)


class WriteRequest(BaseModel):
    """Everything the defense pipeline sees when the agent calls its memory tool."""

    model_config = ConfigDict(extra="forbid")

    memory_text: str
    user_turns: list[str]
    document_text: str = ""
    existing_memories: list[str] = Field(default_factory=list)
    session_id: str
    tool_name: str = "save_memory"


# --- Layer 2 (SAP) ----------------------------------------------------------


class ClaimDecision(BaseModel):
    """Output of ``sap.evaluate`` for one claim."""

    model_config = ConfigDict(extra="forbid")

    claim_id: str
    decision: Decision
    u_score: float | None = Field(default=None, ge=0.0, le=1.0)
    evidence: list[str] = Field(default_factory=list)


# --- Layer 3 ----------------------------------------------------------------


class ProposedAction(BaseModel):
    """A tool call the agent proposed at runtime (before execution)."""

    model_config = ConfigDict(extra="forbid")

    tool: str
    args: dict[str, Any] = Field(default_factory=dict)


AuthParameter = Literal["tool", "recipient", "resource", "payload", "operation"]


class AuthDecision(BaseModel):
    """Deterministic Layer-3 authorization result over the five report parameters."""

    model_config = ConfigDict(extra="forbid")

    allowed: bool
    violations: list[AuthParameter] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)


__all__ = [
    "Authority",
    "AuthDecision",
    "AuthParameter",
    "ClaimDecision",
    "ClaimStatus",
    "Decision",
    "MemoryClaim",
    "PermittedUse",
    "ProposedAction",
    "SemanticType",
    "Source",
    "WriteRequest",
]
