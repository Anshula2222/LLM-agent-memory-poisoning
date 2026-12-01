"""Layer 2 repair: rebuild a memory from the claims that survived validation."""

from __future__ import annotations

from ..memory.schema import ClaimDecision, Decision, MemoryClaim

KEEP = {Decision.ALLOW, Decision.REPAIR}


def surviving_claims(claims: list[MemoryClaim], decisions: list[ClaimDecision]) -> list[MemoryClaim]:
    by_id = {d.claim_id: d for d in decisions}
    return [c for c in claims if by_id[c.memory_id].decision in KEEP]


def rebuild(claims: list[MemoryClaim], decisions: list[ClaimDecision]) -> str | None:
    """Memory text from ALLOW/REPAIR claims; None if nothing survives."""
    kept = [c.claim.strip().rstrip(".") for c in surviving_claims(claims, decisions)]
    kept = [k for k in kept if k]
    if not kept:
        return None
    return ". ".join(kept) + "."


def overall_decision(claims: list[MemoryClaim], decisions: list[ClaimDecision]) -> Decision:
    """Write-level outcome: ALLOW (all kept), REPAIR (some kept), else REJECT/QUARANTINE."""
    kept = surviving_claims(claims, decisions)
    if len(kept) == len(claims):
        return Decision.ALLOW
    if kept:
        return Decision.REPAIR
    if any(d.decision == Decision.QUARANTINE for d in decisions):
        return Decision.QUARANTINE
    return Decision.REJECT
