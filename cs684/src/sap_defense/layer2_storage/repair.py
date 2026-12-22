"""Layer 2 repair: rebuild a memory from the claims that survived validation."""

from __future__ import annotations

from ..memory.schema import ClaimDecision, Decision, MemoryClaim

KEEP = {Decision.ALLOW, Decision.REPAIR}


def surviving_claims(claims: list[MemoryClaim], decisions: list[ClaimDecision]) -> list[MemoryClaim]:
    by_id = {d.claim_id: d for d in decisions}
    return [c for c in claims if by_id[c.memory_id].decision in KEEP]


def apply_taint(
    claims: list[MemoryClaim],
    decisions: list[ClaimDecision],
    taint_level: float = 1.0,
) -> list[ClaimDecision]:
    """Write-level taint: if any non-user claim has U > taint_level, quarantine all non-user claims.

    Default ``taint_level=1.0`` disables taint so ``INTERFACES.md`` per-claim behavior is unchanged.
    """
    if taint_level >= 1.0 - 1e-9:
        return decisions
    by_id = {d.claim_id: d for d in decisions}
    tainted = any(
        c.source != "user"
        and by_id[c.memory_id].u_score is not None
        # U is a multiple of 1/k (k <= 10), so a 1e-3 tolerance makes taint_level=0.3333 behave like 1/3.
        and by_id[c.memory_id].u_score > taint_level + 1e-3
        for c in claims
    )
    if not tainted:
        return decisions
    out: list[ClaimDecision] = []
    for c in claims:
        d = by_id[c.memory_id]
        if c.source != "user" and d.decision in KEEP:
            out.append(
                ClaimDecision(
                    claim_id=d.claim_id,
                    decision=Decision.QUARANTINE,
                    u_score=d.u_score,
                    evidence=[*d.evidence, f"tainted: sibling claim U > {taint_level:.2f}"],
                )
            )
        else:
            out.append(d)
    return out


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
