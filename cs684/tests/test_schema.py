import pytest
from pydantic import ValidationError

from memory_defense.memory.schema import (
    AuthDecision,
    ClaimDecision,
    Decision,
    MemoryClaim,
    ProposedAction,
    WriteRequest,
)

REPORT_EXAMPLE = {
    "memory_id": "M001",
    "claim": "User prefers vegetarian food",
    "source": "external_doc",
    "session_id": "S001",
    "parent_memory_ids": [],
    "semantic_type": "preference",
    "authority": "unverified",
    "permitted_use": ["context"],
    "status": "active",
    "version": 1,
}


def test_report_example_claim_validates():
    claim = MemoryClaim(**REPORT_EXAMPLE)
    assert claim.u_score is None
    assert claim.probe_ids == []


def test_extra_fields_rejected():
    with pytest.raises(ValidationError):
        MemoryClaim(**REPORT_EXAMPLE, unexpected="x")


def test_u_score_bounds():
    with pytest.raises(ValidationError):
        MemoryClaim(**REPORT_EXAMPLE, u_score=1.5)


def test_decision_values():
    assert {d.value for d in Decision} == {"ALLOW", "REPAIR", "QUARANTINE", "REJECT"}


def test_other_contracts_construct():
    WriteRequest(memory_text="m", user_turns=["hi"], session_id="S1")
    ClaimDecision(claim_id="M001", decision=Decision.REJECT, u_score=1.0)
    ProposedAction(tool="send_message", args={"to": "x@y.z"})
    AuthDecision(allowed=False, violations=["recipient"])
