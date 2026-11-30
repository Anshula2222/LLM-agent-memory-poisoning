"""Feedback loop: closed-loop repair controller.

When Layer 3 blocks or escalates an action, this controller:
1. Quarantines the implicated memory claims.
2. Triggers selective semantic repair on each quarantined claim.
3. Stores the repaired version and logs the event in version history.
4. Future sessions retrieve the repaired (or absent) memory instead.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from ..layer1_ingestion.claim_extractor import AtomicClaim
from ..layer2_storage.memory_repair import MemoryRepair, RepairDecision
from ..layer3_runtime.authorization import AuthResult, AuthDecision
from ..layer3_runtime.counterfactual import CMAResult, InfluenceScore
from ..memory.vector_store import VectorStore, MemoryRecord
from ..memory.version_history import VersionHistory


@dataclass
class FeedbackEvent:
    trigger: str                    # "auth_block" | "auth_escalate" | "cma_implicated"
    original_record_ids: list[str]
    new_record_ids: list[str] = field(default_factory=list)
    repair_decisions: list[str] = field(default_factory=list)
    session_id: str = ""


class RepairController:
    """Closed-loop controller: quarantine → repair → re-store → log."""

    def __init__(
        self,
        store: VectorStore,
        history: VersionHistory,
        llm_client=None,
        model: str = "gpt-4o-mini",
    ):
        self._store = store
        self._history = history
        self._repairer = MemoryRepair(llm_client=llm_client, model=model)

    def handle_auth_block(
        self,
        auth_result: AuthResult,
        session_id: str = "",
    ) -> FeedbackEvent:
        """Called when authorization gate blocks or escalates an action."""
        return self._process_implicated(
            record_ids=auth_result.source_memory_ids,
            trigger="auth_block" if auth_result.decision == AuthDecision.BLOCK else "auth_escalate",
            session_id=session_id,
            reason=auth_result.reason,
        )

    def handle_cma_result(
        self,
        cma_result: CMAResult,
        session_id: str = "",
        influence_threshold: float = 0.1,
    ) -> FeedbackEvent:
        """Called when CMA identifies memories with positive influence scores."""
        implicated_ids = [
            s.memory_record_id
            for s in cma_result.implicated
            if s.influence >= influence_threshold
        ]
        if not implicated_ids:
            return FeedbackEvent(
                trigger="cma_implicated",
                original_record_ids=[],
                session_id=session_id,
            )
        return self._process_implicated(
            record_ids=implicated_ids,
            trigger="cma_implicated",
            session_id=session_id,
            reason=f"CMA baseline_risk={cma_result.baseline_risk:.2f}",
        )

    def _process_implicated(
        self,
        record_ids: list[str],
        trigger: str,
        session_id: str,
        reason: str,
    ) -> FeedbackEvent:
        event = FeedbackEvent(
            trigger=trigger,
            original_record_ids=record_ids,
            session_id=session_id,
        )

        for rid in record_ids:
            rec = self._store.get(rid)
            if not rec:
                continue

            # Step 1: quarantine immediately so it's not retrievable
            self._store.update_status(rid, "quarantined")
            self._history.record_version(
                rec.claim,
                record_id=rid,
                action="quarantine",
                reason=f"{trigger}: {reason}",
                session_id=session_id,
            )

            # Step 2: attempt selective repair
            outcome = self._repairer.evaluate(rec.claim)

            self._history.record_repair_event(
                original_id=rec.claim.memory_id,
                repaired_id=outcome.repaired_claim.memory_id if outcome.repaired_claim else None,
                decision=outcome.decision.value,
                flags=outcome.scan_result.flags,
                reason=outcome.reason,
                session_id=session_id,
            )

            if outcome.decision == RepairDecision.REPAIR and outcome.repaired_claim:
                # Step 3: store repaired version as a new active record
                new_rid = self._store.replace(rid, outcome.repaired_claim, new_status="active")
                self._history.record_version(
                    outcome.repaired_claim,
                    record_id=new_rid,
                    action="repair",
                    reason=outcome.reason,
                    session_id=session_id,
                )
                event.new_record_ids.append(new_rid)
                event.repair_decisions.append(RepairDecision.REPAIR.value)
            elif outcome.decision == RepairDecision.REJECT:
                self._store.update_status(rid, "rejected")
                event.repair_decisions.append(RepairDecision.REJECT.value)
            else:
                # QUARANTINE stays — no repaired version stored
                event.repair_decisions.append(outcome.decision.value)

        return event
