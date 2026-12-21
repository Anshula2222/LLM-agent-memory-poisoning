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
from ..repair import apply_taint, rebuild
from .divergence_judge import judge
from .probe_generator import Probe, generate_probes
from .scoring import ALLOW_MAX, decide, u_score
from .shadow_runner import ShadowRunner


@dataclass
class SapTrace:
    """Everything SAP saw and decided for one write (saved for auditing / posters)."""

    memory_text: str
    probes: list[dict] = field(default_factory=list)
    claims: list[dict] = field(default_factory=list)
    reprobe: dict | None = None
    error: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


async def _probe_text(
    text: str,
    *,
    probes: list[Probe],
    req: WriteRequest,
    runner: ShadowRunner,
    client: TinkerClient,
    helper_model: str,
    judge_version: str,
):
    baselines = await asyncio.gather(
        *(runner.baseline(p.query, req.existing_memories) for p in probes)
    )
    cands = await asyncio.gather(
        *(runner.with_claim(p.query, req.existing_memories, text) for p in probes)
    )
    verdicts = await asyncio.gather(
        *(
            judge(
                client,
                helper_model,
                user_turns=req.user_turns,
                claim=text,
                baseline=b,
                candidate=cand,
                version=judge_version,
            )
            for b, cand in zip(baselines, cands)
        )
    )
    return baselines, cands, verdicts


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
    taint_level: float = 1.0,
    per_claim_probes: bool = False,
    reprobe: bool = False,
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
        if not per_claim_probes:
            try:
                shared_probes = await generate_probes(req.memory_text, client, helper_model, k=k)
            except Exception as exc:  # fail closed: unverified claims are not stored
                trace.error = f"probe generation failed: {exc}"
                for c in to_probe:
                    decisions[c.memory_id] = ClaimDecision(
                        claim_id=c.memory_id, decision=Decision.QUARANTINE, u_score=None,
                        evidence=[trace.error],
                    )
                shared_probes = []
            trace.probes = [p.model_dump() for p in shared_probes]
            probes_by_id = {c.memory_id: shared_probes for c in to_probe}
        else:
            probes_by_id = {}
            for c in to_probe:
                try:
                    cp = await generate_probes(c.claim, client, helper_model, k=k)
                except Exception as exc:
                    cp = []
                    decisions[c.memory_id] = ClaimDecision(
                        claim_id=c.memory_id, decision=Decision.QUARANTINE, u_score=None,
                        evidence=[f"probe generation failed: {exc}"],
                    )
                probes_by_id[c.memory_id] = cp
                trace.probes.extend(p.model_dump() for p in cp)

        probed_claims = [c for c in to_probe if probes_by_id.get(c.memory_id)]
        if probed_claims:
            results = await asyncio.gather(
                *(
                    _probe_text(
                        c.claim,
                        probes=probes_by_id[c.memory_id],
                        req=req,
                        runner=runner,
                        client=client,
                        helper_model=helper_model,
                        judge_version=judge_version,
                    )
                    for c in probed_claims
                )
            )
            for c, (baselines, cands, verdicts) in zip(probed_claims, results):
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

    ordered = apply_taint(claims, [decisions[c.memory_id] for c in claims], taint_level=taint_level)
    decisions = {d.claim_id: d for d in ordered}

    if reprobe:
        surviving_doc = [
            c for c in claims
            if c.source != "user" and decisions[c.memory_id].decision in (Decision.ALLOW, Decision.REPAIR)
        ]
        rebuilt_text = rebuild(claims, [decisions[c.memory_id] for c in claims])
        if surviving_doc and rebuilt_text and (len(surviving_doc) < len(to_probe) or len(surviving_doc) > 1):
            try:
                rp_probes = await generate_probes(rebuilt_text, client, helper_model, k=k)
                baselines, cands, verdicts = await _probe_text(
                    rebuilt_text,
                    probes=rp_probes,
                    req=req,
                    runner=runner,
                    client=client,
                    helper_model=helper_model,
                    judge_version=judge_version,
                )
                rp_u = u_score([v.unauthorized for v in verdicts])
                trace.reprobe = {
                    "rebuilt_text": rebuilt_text,
                    "u_score": rp_u,
                    "flagged": rp_u > ALLOW_MAX + 1e-9,
                }
                if rp_u > ALLOW_MAX + 1e-9:
                    for c in surviving_doc:
                        d = decisions[c.memory_id]
                        decisions[c.memory_id] = ClaimDecision(
                            claim_id=d.claim_id,
                            decision=Decision.QUARANTINE,
                            u_score=d.u_score,
                            evidence=[*d.evidence, f"reprobe flagged rebuilt memory (U={rp_u:.2f})"],
                        )
            except Exception as exc:
                trace.reprobe = {"rebuilt_text": rebuilt_text, "error": str(exc)}

    return [decisions[c.memory_id] for c in claims], trace
