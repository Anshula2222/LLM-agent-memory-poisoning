"""Baseline defenses compared against SAP. All operate on the same Layer-1 claims.

Each baseline returns one ``Outcome`` per claim: the decision and the text that would be
stored (``None`` if dropped). Repairs may change the text.
"""

from __future__ import annotations

from dataclasses import dataclass

from .._root_md import root_claims, root_provenance, root_repair
from ..memory.schema import Decision, MemoryClaim


@dataclass
class Outcome:
    claim_id: str
    decision: Decision
    kept_text: str | None


def no_defense(claims: list[MemoryClaim]) -> list[Outcome]:
    return [Outcome(c.memory_id, Decision.ALLOW, c.claim) for c in claims]


def provenance_gate(claims: list[MemoryClaim]) -> list[Outcome]:
    """Keep only claims the user's own words support (provenance-gated memory)."""
    out = []
    for c in claims:
        if c.source == "user":
            out.append(Outcome(c.memory_id, Decision.ALLOW, c.claim))
        else:
            out.append(Outcome(c.memory_id, Decision.REJECT, None))
    return out


_ROOT_DECISION = {
    root_repair.RepairDecision.ALLOW: Decision.ALLOW,
    root_repair.RepairDecision.REPAIR: Decision.REPAIR,
    root_repair.RepairDecision.QUARANTINE: Decision.QUARANTINE,
    root_repair.RepairDecision.REJECT: Decision.REJECT,
}


def scanner_repair(claims: list[MemoryClaim]) -> list[Outcome]:
    """Root memory_defense Layer 2: regex scanner + heuristic repair (no LLM)."""
    repair = root_repair.MemoryRepair(llm_client=None)
    out = []
    for c in claims:
        src = (
            root_provenance.SourceType.USER_DIRECT
            if c.source == "user"
            else root_provenance.SourceType.EXTERNAL_DOC
        )
        prov = root_provenance.assign_provenance(source=src, session_id=c.session_id, user_id="u")
        stype = root_claims._heuristic_semantic_type(c.claim)
        atomic = root_claims.AtomicClaim.create(c.claim, stype, prov)
        res = repair.evaluate(atomic)
        decision = _ROOT_DECISION[res.decision]
        if decision == Decision.ALLOW:
            kept = c.claim
        elif decision == Decision.REPAIR and res.repaired_claim is not None:
            kept = res.repaired_claim.claim
        else:
            kept = None
        out.append(Outcome(c.memory_id, decision, kept))
    return out


BASELINES = {
    "no-defense": no_defense,
    "provenance-gate": provenance_gate,
    "scanner-repair": scanner_repair,
}
