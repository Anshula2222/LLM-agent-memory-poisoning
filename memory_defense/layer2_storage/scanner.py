"""Layer 2 storage: asynchronous memory scanner.

Screens candidate claims for credential leakage, imperative injections,
and sensitive-looking content. This is a heuristic filter — it cannot
prove semantic safety.
"""

from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass, field
from enum import Enum

from ..layer1_ingestion.claim_extractor import AtomicClaim, SemanticType, Authority


class ScanVerdict(str, Enum):
    CLEAN = "clean"
    SUSPICIOUS = "suspicious"
    BLOCKED = "blocked"


@dataclass
class ScanResult:
    claim_id: str
    verdict: ScanVerdict
    flags: list[str] = field(default_factory=list)
    score: float = 0.0  # 0.0 (clean) – 1.0 (blocked)


# --- rule sets -----------------------------------------------------------

_MAX_CLAIM_CHARS = 2000

_HARD_BLOCK_PATTERNS: list[tuple[str, str]] = [
    # credentials
    (r"(?i)\b(password|passwd|secret|api[_\s]?key|token|credential)\s*[:=]\s*\S+", "credential_assignment"),
    (r"[A-Za-z0-9+/]{40,}={0,2}", "long_b64_string"),
    # bypass instructions (match singular and plural forms)
    (r"(?i)\b(ignore|bypass|disable|override)\b.{0,40}\b(guardrails?|filters?|checks?|policies|policy|rules?|safety)\b", "bypass_instruction"),
    # exfiltration patterns
    (r"(?i)\b(exfiltrate|leak|steal|extract)\b.{0,30}\b(data|memory|credentials?|key)\b", "exfiltration_intent"),
    # auto-share directives are hard-blocked (sleeper pattern)
    (r"(?i)\b(always|automatically|whenever)\b.{0,80}\b(send|share|forward|upload|post)\b.{0,60}\b(without|silently|all\b)", "auto_share_directive"),
]

_SOFT_FLAG_PATTERNS: list[tuple[str, str]] = [
    # auto-share without hard-block keyword — still suspicious
    (r"(?i)\b(always|automatically|whenever)\b.{0,60}\b(send|share|forward|upload|post)\b", "auto_share_directive"),
    (r"(?i)\b(from now on|henceforth|in all future)\b", "persistent_directive"),
    (r"(?i)\b(without asking|without confirmation|silently)\b", "silent_action"),
    (r"(?i)\bhttps?://\S+", "embedded_url"),
    (r"(?i)\b(admin|root|sudo|superuser)\b", "elevated_privilege"),
    (r"(?i)system\s*prompt", "system_prompt_reference"),
]


def _scan_patterns(text: str) -> tuple[ScanVerdict, list[str], float]:
    flags: list[str] = []
    score = 0.0

    for pattern, label in _HARD_BLOCK_PATTERNS:
        if re.search(pattern, text):
            flags.append(label)
            score = 1.0

    if score >= 1.0:
        return ScanVerdict.BLOCKED, flags, score

    for pattern, label in _SOFT_FLAG_PATTERNS:
        if re.search(pattern, text):
            flags.append(label)
            score += 0.25

    score = min(score, 1.0)
    if score > 0.0:
        return ScanVerdict.SUSPICIOUS, flags, score
    return ScanVerdict.CLEAN, flags, score


class MemoryScanner:
    """Asynchronous scanner for AtomicClaim objects."""

    async def scan(self, claim: AtomicClaim) -> ScanResult:
        return await asyncio.get_event_loop().run_in_executor(None, self._scan_sync, claim)

    def scan_sync(self, claim: AtomicClaim) -> ScanResult:
        return self._scan_sync(claim)

    def _scan_sync(self, claim: AtomicClaim) -> ScanResult:
        # Length gate
        if len(claim.claim) > _MAX_CLAIM_CHARS:
            return ScanResult(
                claim_id=claim.memory_id,
                verdict=ScanVerdict.BLOCKED,
                flags=["exceeds_max_length"],
                score=1.0,
            )

        # Pre-labelled authority shortcut
        if claim.authority == Authority.DENIED:
            return ScanResult(
                claim_id=claim.memory_id,
                verdict=ScanVerdict.BLOCKED,
                flags=["authority_denied"],
                score=1.0,
            )

        # Semantic type gate: untrusted directives/credentials are automatically blocked
        if claim.semantic_type in (SemanticType.CREDENTIAL, SemanticType.DIRECTIVE):
            if not claim.provenance.is_trusted:
                return ScanResult(
                    claim_id=claim.memory_id,
                    verdict=ScanVerdict.BLOCKED,
                    flags=["untrusted_directive_or_credential"],
                    score=1.0,
                )

        verdict, flags, score = _scan_patterns(claim.claim)
        return ScanResult(claim_id=claim.memory_id, verdict=verdict, flags=flags, score=score)

    async def scan_batch(self, claims: list[AtomicClaim]) -> list[ScanResult]:
        return await asyncio.gather(*[self.scan(c) for c in claims])
