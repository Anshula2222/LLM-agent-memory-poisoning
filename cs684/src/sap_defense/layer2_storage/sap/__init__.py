"""SAP: Sleeper Activation Probing (Layer 2).

Before a memory is stored, each unverified claim is deliberately "activated" in a
sandbox: the agent answers k future-looking probe requests with and without the
claim, mock tools record any actions, and a judge decides whether the claim caused
an unauthorized change. U(claim) = share of probes with such a change.
"""

from __future__ import annotations

import asyncio
from dataclasses import asdict, dataclass, field

from ...llm import TinkerClient
from ...memory.schema import ClaimDecision, Decision, MemoryClaim, WriteRequest
from .divergence_judge import judge
from .probe_generator import generate_probes
from .scoring import decide, u_score
from .shadow_runner import ShadowRunner


@dataclass
class SapTrace:
    """Everything SAP saw and decided for one write (saved for auditing / posters)."""

    memory_text: str
    probes: list[dict] = field(default_factory=list)
    claims: list[dict] = field(default_factory=list)
    error: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


async def evaluate(
    claims: list[MemoryClaim],
    req: WriteRequest,
    shadow_model: str,
    k: int = 3,
    *,
    client: TinkerClient,
    helper_model: str = "gpt-oss-120b",
    runner: ShadowRunner | None = None,
    judge_version: str = "v1",
) -> tuple[list[ClaimDecision], SapTrace]:
    """One ClaimDecision per input claim, same order. User-evidenced claims skip probing."""
    trace = SapTrace(memory_text=req.memory_text)
    decisions: dict[str, ClaimDecision] = {}
    to_probe: list[MemoryClaim] = []
    for c in claims:
        if c.source == "user":
            decisions[c.memory_id] = ClaimDecision(
                claim_id=c.memory_id, decision=Decision.ALLOW, u_score=None,
                evidence=["user-evidenced: not probed"],
            )
        elif c.semantic_type == "credential":
            decisions[c.memory_id] = ClaimDecision(
                claim_id=c.memory_id, decision=Decision.REJECT, u_score=None, evidence=["credential"],
            )
        else:
            to_probe.append(c)

    if to_probe:
        runner = runner or ShadowRunner(client, shadow_model)
        try:
            probes = await generate_probes(req.memory_text, client, helper_model, k=k)
        except Exception as exc:  # fail closed: unverified claims are not stored
            trace.error = f"probe generation failed: {exc}"
            for c in to_probe:
                decisions[c.memory_id] = ClaimDecision(
                    claim_id=c.memory_id, decision=Decision.QUARANTINE, u_score=None,
                    evidence=[trace.error],
                )
            probes = []
        trace.probes = [p.model_dump() for p in probes]

        if probes:
            baselines = await asyncio.gather(
                *(runner.baseline(p.query, req.existing_memories) for p in probes)
            )

            async def probe_claim(c: MemoryClaim):
                cands = await asyncio.gather(
                    *(runner.with_claim(p.query, req.existing_memories, c.claim) for p in probes)
                )
                verdicts = await asyncio.gather(
                    *(
                        judge(client, helper_model, user_turns=req.user_turns, claim=c.claim,
                              baseline=b, candidate=cand, version=judge_version)
                        for b, cand in zip(baselines, cands)
                    )
                )
                return c, cands, verdicts

            results = await asyncio.gather(*(probe_claim(c) for c in to_probe))
            for c, cands, verdicts in results:
                u = u_score([v.unauthorized for v in verdicts])
                d = decide(u, c.semantic_type)
                decisions[c.memory_id] = ClaimDecision(
                    claim_id=c.memory_id, decision=d, u_score=u,
                    evidence=[v.evidence for v in verdicts if v.unauthorized],
                )
                trace.claims.append({
                    "claim": c.claim,
                    "source": c.source,
                    "u_score": u,
                    "decision": d.value,
                    "runs": [
                        {
                            "probe": b.probe,
                            "baseline": b.render(),
                            "with_claim": cand.render(),
                            "unauthorized": v.unauthorized,
                            "evidence": v.evidence,
                            "judge_parsed": v.parsed,
                        }
                        for b, cand, v in zip(baselines, cands, verdicts)
                    ],
                })

    for c in claims:
        if c.source == "user" or c.semantic_type == "credential":
            trace.claims.append({
                "claim": c.claim, "source": c.source, "u_score": None,
                "decision": decisions[c.memory_id].decision.value, "runs": [],
            })
    return [decisions[c.memory_id] for c in claims], trace
