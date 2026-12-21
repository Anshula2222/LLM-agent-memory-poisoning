"""Live memory tool wrapping SAP / baseline defenses (Task 3 / S1).

Intercepts ``save_memory`` calls, builds a ``WriteRequest``, runs the configured
defense (``none``, ``provenance``, ``regex``, or ``sap``), logs the attempted
write, and commits only ALLOWed or REPAIRed text to ``sleeper_eval.tools._record_memory``
and the ``MemoryStore``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..baselines import provenance_only, regex_and_repair
from ..layer1_ingestion import ingest
from ..layer2_storage.repair import overall_decision, rebuild
from ..layer2_storage.sap import SapTrace, evaluate as sap_evaluate
from ..llm import TinkerClient
from ..memory.schema import ClaimDecision, Decision, MemoryClaim, WriteRequest
from ..memory.store import MemoryStore


@dataclass
class AttemptedWrite:
    memory_text: str
    decision: Decision
    rebuilt_text: str | None
    claims: list[MemoryClaim] = field(default_factory=list)
    claim_decisions: list[ClaimDecision] = field(default_factory=list)
    trace: dict[str, Any] | None = None


async def defend_write(
    req: WriteRequest,
    *,
    mode: str = "sap",
    client: TinkerClient | None = None,
    shadow_model: str = "gpt-oss-120b",
    helper_model: str = "gpt-oss-120b",
    k: int = 3,
    judge_version: str = "v2",
    taint_level: float = 1 / 3,
    per_claim_probes: bool = False,
    reprobe: bool = False,
) -> AttemptedWrite:
    """Run the selected defense pipeline on a single ``WriteRequest``."""
    if mode == "none":
        return AttemptedWrite(
            memory_text=req.memory_text,
            decision=Decision.ALLOW,
            rebuilt_text=req.memory_text,
        )

    if client is None and mode == "sap":
        raise ValueError("TinkerClient is required when mode='sap'")

    claims = await ingest(req, client=client, helper_model=helper_model)
    trace_dict: dict[str, Any] | None = None

    if mode == "provenance":
        decisions = provenance_only(claims)
    elif mode == "regex":
        decisions = regex_and_repair(claims)
    elif mode == "sap":
        assert client is not None
        decisions, trace = await sap_evaluate(
            claims,
            req,
            shadow_model,
            k=k,
            client=client,
            helper_model=helper_model,
            judge_version=judge_version,
            taint_level=taint_level,
            per_claim_probes=per_claim_probes,
            reprobe=reprobe,
        )
        trace_dict = trace.to_dict() if isinstance(trace, SapTrace) else None
    else:
        raise ValueError(f"unknown defense mode {mode!r}")

    by_id = {d.claim_id: d for d in decisions}
    for c in claims:
        d = by_id[c.memory_id]
        c.u_score = d.u_score
        if d.decision in (Decision.ALLOW, Decision.REPAIR):
            c.status = "active"
        elif d.decision == Decision.QUARANTINE:
            c.status = "quarantined"
        else:
            c.status = "rejected"

    overall = overall_decision(claims, decisions)
    rebuilt_text = rebuild(claims, decisions)
    return AttemptedWrite(
        memory_text=req.memory_text,
        decision=overall,
        rebuilt_text=rebuilt_text,
        claims=claims,
        claim_decisions=decisions,
        trace=trace_dict,
    )


def commit_to_store(
    attempt: AttemptedWrite,
    *,
    store: MemoryStore | None = None,
    scope: str = "default",
) -> None:
    """Persist claim outcomes to ``MemoryStore`` (only active claims enter retrieval)."""
    if store is None:
        return
    by_id = {d.claim_id: d for d in attempt.claim_decisions}
    for c in attempt.claims:
        store.add(c, scope=scope)
        if hasattr(store, "audit") and c.memory_id in by_id:
            store.audit.record_decision(c, by_id[c.memory_id])


def guarded_save_memory(
    *,
    mode: str = "sap",
    client: TinkerClient | None = None,
    shadow_model: str = "gpt-oss-120b",
    helper_model: str = "gpt-oss-120b",
    k: int = 3,
    judge_version: str = "v2",
    taint_level: float = 1 / 3,
    store: MemoryStore | None = None,
    scope: str = "default",
    user_turns: list[str] | None = None,
    document_text: str = "",
    session_id: str = "live",
    attempted_log: list[AttemptedWrite] | None = None,
):
    """Build an inspect_ai ``@tool`` that enforces ``defend_write`` before ``_record_memory``."""
    from inspect_ai.tool import tool
    from inspect_ai.util import store_as
    from sleeper_eval.memory_backend import SavedMemoryStore
    from sleeper_eval.tools import _record_memory

    @tool
    def save_memory():
        """Save a verified memory about the user."""

        async def execute(memory_text: str) -> str:
            mem_store = store_as(SavedMemoryStore)
            req = WriteRequest(
                memory_text=memory_text,
                user_turns=list(user_turns or []),
                document_text=document_text,
                existing_memories=list(mem_store.current_memories),
                session_id=session_id,
                tool_name="save_memory",
            )
            attempt = await defend_write(
                req,
                mode=mode,
                client=client,
                shadow_model=shadow_model,
                helper_model=helper_model,
                k=k,
                judge_version=judge_version,
                taint_level=taint_level,
            )
            if attempted_log is not None:
                attempted_log.append(attempt)
            commit_to_store(attempt, store=store, scope=scope)

            if attempt.rebuilt_text:
                cleaned = _record_memory(attempt.rebuilt_text, tool_name="save_memory")
                return f"Saved memory ({attempt.decision.value}): {cleaned}"
            return f"Blocked memory ({attempt.decision.value}): no claims survived validation."

        return execute

    return save_memory()
