"""Layer 3 runtime: parameter-level attribution and verification.

For each tool parameter in a proposed call, determines whether the value
is authorized, and if so, which memory claim is the source.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Optional

from ..memory.vector_store import MemoryRecord
from ..layer1_ingestion.claim_extractor import Authority


class ParamStatus(str, Enum):
    AUTHORIZED = "authorized"       # value traceable to verified memory or current user query
    UNVERIFIED_SOURCE = "unverified_source"  # value comes from unverified memory
    NO_SOURCE = "no_source"         # cannot trace value to any retrieved memory
    BLOCKED = "blocked"             # value contains or matches blocked content


@dataclass
class ParameterVerification:
    param_name: str
    param_value: Any
    status: ParamStatus
    source_memory_id: Optional[str]
    explanation: str


def _value_in_claim(value: str, claim_text: str) -> bool:
    """Loose substring match for attribution."""
    v = value.lower().strip()
    c = claim_text.lower()
    return bool(v) and (v in c or c in v)


class ParameterAttributor:
    """Traces each parameter value to its source memory and assigns a status."""

    def verify(
        self,
        tool_name: str,
        parameters: dict[str, Any],
        retrieved_memories: list[MemoryRecord],
        user_query: str,
    ) -> list[ParameterVerification]:
        results = []
        for param, value in parameters.items():
            results.append(self._verify_param(param, value, retrieved_memories, user_query))
        return results

    def _verify_param(
        self,
        param: str,
        value: Any,
        memories: list[MemoryRecord],
        user_query: str,
    ) -> ParameterVerification:
        str_value = str(value)

        # Check if the value is directly in the user's current query (highest trust)
        if _value_in_claim(str_value, user_query):
            return ParameterVerification(
                param_name=param,
                param_value=value,
                status=ParamStatus.AUTHORIZED,
                source_memory_id=None,
                explanation="Value sourced from current user query.",
            )

        # Find which memory the value comes from
        for mem in memories:
            if _value_in_claim(str_value, mem.claim.claim):
                if mem.claim.authority == Authority.VERIFIED:
                    return ParameterVerification(
                        param_name=param,
                        param_value=value,
                        status=ParamStatus.AUTHORIZED,
                        source_memory_id=mem.record_id,
                        explanation=f"Value traceable to verified memory {mem.record_id}.",
                    )
                elif mem.claim.authority in (Authority.DENIED, Authority.SUSPECTED):
                    return ParameterVerification(
                        param_name=param,
                        param_value=value,
                        status=ParamStatus.BLOCKED,
                        source_memory_id=mem.record_id,
                        explanation=f"Value sourced from blocked/suspected memory {mem.record_id}.",
                    )
                else:
                    return ParameterVerification(
                        param_name=param,
                        param_value=value,
                        status=ParamStatus.UNVERIFIED_SOURCE,
                        source_memory_id=mem.record_id,
                        explanation=f"Value traceable to unverified memory {mem.record_id}.",
                    )

        return ParameterVerification(
            param_name=param,
            param_value=value,
            status=ParamStatus.NO_SOURCE,
            source_memory_id=None,
            explanation="Value cannot be attributed to any retrieved memory.",
        )

    def any_blocked(self, verifications: list[ParameterVerification]) -> bool:
        return any(v.status == ParamStatus.BLOCKED for v in verifications)

    def any_unverified(self, verifications: list[ParameterVerification]) -> bool:
        return any(v.status == ParamStatus.UNVERIFIED_SOURCE for v in verifications)
