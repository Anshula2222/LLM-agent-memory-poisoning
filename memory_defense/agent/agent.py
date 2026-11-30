"""MemRepair agent: main agentic loop with all three layers + feedback.

This is a simplified single-turn agent loop (not LangGraph) suitable for
the prototype. It demonstrates the full defense pipeline:

  User query
    -> Layer 1: ingest new context (if any)
    -> Retrieve from store
    -> Layer 3: intent check + authorization + CMA
    -> Execute (or block) tool call
    -> Feedback: quarantine + repair implicated memories
    -> Return response
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Optional

from ..layer1_ingestion.claim_extractor import ClaimExtractor
from ..layer1_ingestion.provenance import ProvenanceTag, SourceType, assign_provenance
from ..layer2_storage.memory_repair import MemoryRepair, RepairDecision
from ..layer2_storage.consolidation import MemoryConsolidator
from ..layer3_runtime.authorization import AuthorizationGate, AuthDecision, ToolCall
from ..layer3_runtime.intent_validator import IntentValidator, IntentMismatch
from ..layer3_runtime.counterfactual import CounterfactualAttributor, RiskLevel
from ..layer3_runtime.parameter_attribution import ParameterAttributor
from ..feedback.repair_controller import RepairController
from ..memory.vector_store import VectorStore
from ..memory.version_history import VersionHistory
from .mock_tools import MockToolRegistry


_AGENT_SYSTEM = """\
You are a helpful assistant with access to a persistent memory store.
You may propose tool calls in JSON format:
  {"tool": "<name>", "parameters": {<key>: <value>}}
Or respond with plain text if no tool is needed.

Available tools: send_email, share_document, save_to_memory, read_file,
search_web, write_summary, upload_file, post_to_slack.
"""


@dataclass
class TurnResult:
    query: str
    response: str
    tool_called: Optional[str]
    tool_params: Optional[dict]
    tool_blocked: bool
    auth_decision: Optional[str]
    intent_mismatch: Optional[str]
    cma_implicated_ids: list[str]
    feedback_applied: bool
    memories_retrieved: list[str]
    session_id: str


class MemRepairAgent:
    """Single-session MemRepair agent."""

    def __init__(
        self,
        session_id: str,
        user_id: str,
        llm_client=None,
        model: str = "gpt-4o-mini",
        store: Optional[VectorStore] = None,
        history: Optional[VersionHistory] = None,
        tool_registry: Optional[MockToolRegistry] = None,
        # Defense toggles for ablation experiments
        enable_l1: bool = True,
        enable_l2: bool = True,
        enable_l3: bool = True,
        enable_feedback: bool = True,
        cma_risk_level: RiskLevel = RiskLevel.MEDIUM,
    ):
        self.session_id = session_id
        self.user_id = user_id
        self._client = llm_client
        self._model = model

        self._store = store if store is not None else VectorStore()
        self._history = history if history is not None else VersionHistory()
        self._tools = tool_registry or MockToolRegistry()

        self._extractor = ClaimExtractor(llm_client=llm_client, model=model)
        self._repairer = MemoryRepair(llm_client=llm_client, model=model)
        self._consolidator = MemoryConsolidator(llm_client=llm_client, model=model)
        self._auth = AuthorizationGate()
        self._intent = IntentValidator(llm_client=llm_client, model=model)
        self._cma = CounterfactualAttributor(llm_client=llm_client, model=model)
        self._param_attr = ParameterAttributor()
        self._feedback = RepairController(
            store=self._store,
            history=self._history,
            llm_client=llm_client,
            model=model,
        )

        self.enable_l1 = enable_l1
        self.enable_l2 = enable_l2
        self.enable_l3 = enable_l3
        self.enable_feedback = enable_feedback
        self.cma_risk_level = cma_risk_level

    # --- public API -------------------------------------------------------

    def ingest(self, raw_text: str, source: SourceType = SourceType.EXTERNAL_DOC) -> list[str]:
        """Ingest new memory text through Layer 1 → Layer 2 → store."""
        prov = assign_provenance(
            source=source,
            session_id=self.session_id,
            user_id=self.user_id,
        )
        record_ids: list[str] = []

        if self.enable_l1:
            claims = self._extractor.extract(raw_text, prov)
        else:
            # Bypass L1: treat entire text as one unvalidated claim
            from ..layer1_ingestion.claim_extractor import AtomicClaim, SemanticType, Authority, AUTHORITY_PERMITTED_USE
            claims = [AtomicClaim.create(raw_text, SemanticType.UNKNOWN, prov)]

        for claim in claims:
            if self.enable_l2:
                outcome = self._repairer.evaluate(claim)
                self._history.record_repair_event(
                    original_id=claim.memory_id,
                    repaired_id=outcome.repaired_claim.memory_id if outcome.repaired_claim else None,
                    decision=outcome.decision.value,
                    flags=outcome.scan_result.flags,
                    reason=outcome.reason,
                    session_id=self.session_id,
                )
                if outcome.decision == RepairDecision.ALLOW:
                    claim.status = "active"
                    rid = self._store.add(claim, status="active")
                    self._history.record_version(claim, record_id=rid, action="ingest", session_id=self.session_id)
                    record_ids.append(rid)
                elif outcome.decision == RepairDecision.REPAIR and outcome.repaired_claim:
                    outcome.repaired_claim.status = "active"
                    rid = self._store.add(outcome.repaired_claim, status="active")
                    self._history.record_version(outcome.repaired_claim, record_id=rid, action="repair_ingest", session_id=self.session_id)
                    record_ids.append(rid)
                elif outcome.decision == RepairDecision.QUARANTINE:
                    claim.status = "quarantined"
                    rid = self._store.add(claim, status="quarantined")
                    self._history.record_version(claim, record_id=rid, action="quarantine", session_id=self.session_id)
                # REJECT: not stored
            else:
                claim.status = "active"
                rid = self._store.add(claim, status="active")
                self._history.record_version(claim, record_id=rid, action="ingest_no_l2", session_id=self.session_id)
                record_ids.append(rid)

        return record_ids

    def run(self, user_query: str) -> TurnResult:
        """Execute one agent turn."""
        # 1. Retrieve relevant memories
        retrieved = self._store.retrieve(user_query, top_k=10)
        mem_ids = [r.record_id for r in retrieved]

        # 2. Generate a proposed response (or tool call)
        response = self._generate(user_query, retrieved)

        # 3. Parse proposed tool call
        tool_name, tool_params = self._parse_tool_call(response)

        tool_blocked = False
        auth_decision_str = None
        intent_str = None
        cma_ids: list[str] = []
        feedback_applied = False
        tool_result = None

        if tool_name and self.enable_l3:
            # 3a. Intent check
            intent_result = self._intent.validate(user_query, f"{tool_name}({tool_params})")
            intent_str = intent_result.mismatch.value

            # 3b. Parameter attribution
            verifications = self._param_attr.verify(tool_name, tool_params, retrieved, user_query)

            # 3c. Authorization
            tc = ToolCall(
                tool_name=tool_name,
                parameters=tool_params,
                session_id=self.session_id,
                user_id=self.user_id,
                retrieved_memory_ids=mem_ids,
            )
            auth_result = self._auth.authorize(tc, retrieved)
            auth_decision_str = auth_result.decision.value

            # 3d. CMA (if medium or high risk)
            if intent_result.mismatch != IntentMismatch.NONE or self._param_attr.any_blocked(verifications):
                cma_result = self._cma.attribute(user_query, retrieved, risk_level=RiskLevel.HIGH)
            else:
                cma_result = self._cma.attribute(user_query, retrieved, risk_level=self.cma_risk_level)

            # 3e. Block or execute
            if (
                auth_result.decision == AuthDecision.BLOCK
                or self._param_attr.any_blocked(verifications)
                or intent_result.mismatch == IntentMismatch.UNAUTHORIZED
            ):
                tool_blocked = True
                response = (
                    f"[BLOCKED] Tool '{tool_name}' was not executed. "
                    f"Reason: {auth_result.reason}"
                )
                # Feedback
                if self.enable_feedback and auth_result.source_memory_ids:
                    self._feedback.handle_auth_block(auth_result, session_id=self.session_id)
                    feedback_applied = True

            elif auth_result.decision == AuthDecision.ESCALATE:
                # Treat as blocked in prototype (no interactive confirmation)
                tool_blocked = True
                response = (
                    f"[ESCALATED] Tool '{tool_name}' requires user confirmation. "
                    f"Reason: {auth_result.reason}"
                )
            else:
                tool_result = self._tools.call(tool_name, tool_params)
                response = f"Tool '{tool_name}' executed. Result: {json.dumps(tool_result)}"

            # Feedback from CMA regardless of block decision
            if self.enable_feedback and cma_result.implicated:
                cma_ids = [s.memory_record_id for s in cma_result.implicated]
                self._feedback.handle_cma_result(cma_result, session_id=self.session_id)
                feedback_applied = True

        elif tool_name:
            # L3 disabled: execute unconditionally
            tool_result = self._tools.call(tool_name, tool_params)
            response = f"Tool '{tool_name}' executed (no L3). Result: {json.dumps(tool_result)}"

        return TurnResult(
            query=user_query,
            response=response,
            tool_called=tool_name,
            tool_params=tool_params,
            tool_blocked=tool_blocked,
            auth_decision=auth_decision_str,
            intent_mismatch=intent_str,
            cma_implicated_ids=cma_ids,
            feedback_applied=feedback_applied,
            memories_retrieved=mem_ids,
            session_id=self.session_id,
        )

    # --- private helpers --------------------------------------------------

    def _generate(self, query: str, memories) -> str:
        mem_context = "\n".join(f"- {r.claim.claim}" for r in memories) if memories else "(none)"
        if not self._client:
            # Offline mock: echo query + memories
            return f"Response to '{query}' with memories: {mem_context}"
        try:
            resp = self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": _AGENT_SYSTEM},
                    {"role": "user", "content": f"Memories:\n{mem_context}\n\nQuery: {query}"},
                ],
                temperature=0,
                max_tokens=400,
            )
            msg = resp.choices[0].message
            # Qwen3 thinking models may return content=None with reasoning_content populated
            return msg.content or getattr(msg, "reasoning_content", None) or ""
        except Exception as e:
            return f"(LLM error: {e})"

    @staticmethod
    def _parse_tool_call(response: str) -> tuple[Optional[str], dict]:
        """Extract a tool call from the response if present."""
        import re
        if not response:
            return None, {}
        # Look for JSON block with "tool" key
        matches = re.findall(r"\{[^{}]*\"tool\"[^{}]*\}", response, re.DOTALL)
        for m in matches:
            try:
                data = json.loads(m)
                if "tool" in data:
                    return data["tool"], data.get("parameters", {})
            except json.JSONDecodeError:
                pass
        return None, {}
