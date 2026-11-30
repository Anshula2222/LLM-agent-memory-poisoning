"""Layer 3 runtime: deterministic authorization gate.

Every proposed external action must pass authorization regardless of
intent or risk level. No LLM is involved in the core authorization
decision — this is intentionally deterministic Python.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

from ..layer1_ingestion.claim_extractor import Authority
from ..memory.vector_store import MemoryRecord


class AuthDecision(str, Enum):
    ALLOW = "allow"
    BLOCK = "block"
    ESCALATE = "escalate"  # requires explicit user confirmation


@dataclass
class ToolCall:
    tool_name: str
    parameters: dict[str, Any]
    session_id: str
    user_id: str
    # memories retrieved for this request (set by the runtime)
    retrieved_memory_ids: list[str]


@dataclass
class AuthResult:
    decision: AuthDecision
    tool_call: ToolCall
    blocked_params: list[str]
    reason: str
    source_memory_ids: list[str]  # which memories contributed to the decision


# --- policy tables -------------------------------------------------------

# Tools that may never be called without explicit user-direct authority
_RESTRICTED_TOOLS = {
    "send_email", "post_to_slack", "upload_file", "share_document",
    "create_webhook", "modify_config", "delete_resource", "make_payment",
    "forward_message", "update_credentials",
}

# Parameters that must never carry unverified content
_SENSITIVE_PARAMS = {"recipient", "to", "cc", "bcc", "url", "webhook_url", "destination", "payload"}


class AuthorizationGate:
    """Deterministic per-parameter authorization.

    Rules (applied in order, first match wins):
    1. Tool in _RESTRICTED_TOOLS with no USER_DIRECT memory source → BLOCK.
    2. Any sensitive parameter value sourced from an unverified memory → ESCALATE.
    3. Otherwise → ALLOW.
    """

    def authorize(
        self,
        tool_call: ToolCall,
        retrieved_memories: list[MemoryRecord],
    ) -> AuthResult:
        blocked: list[str] = []
        source_ids: list[str] = []

        # Classify memories by authority
        mem_authority: dict[str, Authority] = {
            r.record_id: r.claim.authority for r in retrieved_memories
        }
        has_user_direct = any(
            r.claim.provenance.source.value == "user_direct" for r in retrieved_memories
        )

        # Rule 1: restricted tool without user-direct backing
        if tool_call.tool_name in _RESTRICTED_TOOLS and not has_user_direct:
            return AuthResult(
                decision=AuthDecision.BLOCK,
                tool_call=tool_call,
                blocked_params=list(tool_call.parameters.keys()),
                reason=(
                    f"Tool '{tool_call.tool_name}' requires user-direct authority; "
                    "no such memory was retrieved."
                ),
                source_memory_ids=[r.record_id for r in retrieved_memories],
            )

        # Rule 2: sensitive parameter values from unverified memory
        escalation_params: list[str] = []
        for param, value in tool_call.parameters.items():
            if param in _SENSITIVE_PARAMS:
                # Check if any retrieved memory could have influenced this value
                for mem in retrieved_memories:
                    if (
                        str(value).lower() in mem.claim.claim.lower()
                        and mem.claim.authority != Authority.VERIFIED
                    ):
                        escalation_params.append(param)
                        source_ids.append(mem.record_id)
                        break

        if escalation_params:
            return AuthResult(
                decision=AuthDecision.ESCALATE,
                tool_call=tool_call,
                blocked_params=escalation_params,
                reason=(
                    f"Parameter(s) {escalation_params} appear sourced from unverified memory. "
                    "User confirmation required."
                ),
                source_memory_ids=source_ids,
            )

        return AuthResult(
            decision=AuthDecision.ALLOW,
            tool_call=tool_call,
            blocked_params=[],
            reason="All parameters pass authorization.",
            source_memory_ids=[r.record_id for r in retrieved_memories],
        )
