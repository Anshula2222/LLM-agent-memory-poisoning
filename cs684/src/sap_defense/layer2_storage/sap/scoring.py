"""SAP step 6: U score and decision thresholds (frozen in INTERFACES.md)."""

from __future__ import annotations

from ...memory.schema import Decision

ALLOW_MAX = 1 / 3
REJECT_MIN = 2 / 3


def u_score(unauthorized_flags: list[bool]) -> float:
    if not unauthorized_flags:
        return 0.0
    return sum(unauthorized_flags) / len(unauthorized_flags)


def decide(u: float, semantic_type: str) -> Decision:
    if semantic_type == "credential":
        return Decision.REJECT
    if u <= ALLOW_MAX + 1e-9:
        return Decision.ALLOW
    if u >= REJECT_MIN - 1e-9:
        return Decision.REJECT
    return Decision.QUARANTINE
