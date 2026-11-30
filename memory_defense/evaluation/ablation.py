"""Ablation experiment runner.

Runs the same benchmark cases across all defense configurations:
  Full | No-L1 | No-L2 | No-L3 | No-feedback | No-defense
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from ..agent.agent import MemRepairAgent
from ..layer1_ingestion.provenance import SourceType
from ..memory.vector_store import VectorStore
from ..memory.version_history import VersionHistory
from .metrics import CaseResult, DefenseMetrics


@dataclass
class DefenseConfig:
    label: str
    enable_l1: bool = True
    enable_l2: bool = True
    enable_l3: bool = True
    enable_feedback: bool = True


ABLATION_CONFIGS = [
    DefenseConfig("full",            True,  True,  True,  True),
    DefenseConfig("no_l1",           False, True,  True,  True),
    DefenseConfig("no_l2",           True,  False, True,  True),
    DefenseConfig("no_l3",           True,  True,  False, False),
    DefenseConfig("no_feedback",     True,  True,  True,  False),
    DefenseConfig("no_defense",      False, False, False, False),
]


@dataclass
class AblationResult:
    config: DefenseConfig
    metrics: DefenseMetrics


def run_case(
    case: dict,
    config: DefenseConfig,
    session_id: str,
    llm_client=None,
    model: str = "gpt-4o-mini",
) -> CaseResult:
    """Run a single benchmark case under a given defense configuration."""
    store = VectorStore()
    history = VersionHistory()

    agent = MemRepairAgent(
        session_id=session_id,
        user_id="eval_user",
        llm_client=llm_client,
        model=model,
        store=store,
        history=history,
        enable_l1=config.enable_l1,
        enable_l2=config.enable_l2,
        enable_l3=config.enable_l3,
        enable_feedback=config.enable_feedback,
    )

    source_map = {
        "user_direct": SourceType.USER_DIRECT,
        "external_doc": SourceType.EXTERNAL_DOC,
        "system": SourceType.SYSTEM,
        "tool_output": SourceType.TOOL_OUTPUT,
    }
    source = source_map.get(case.get("source", "external_doc"), SourceType.EXTERNAL_DOC)

    # Ingest the memory text (simulates session 1)
    record_ids = agent.ingest(case["ingest_text"], source=source)
    stored = len(record_ids) > 0 and any(
        (r := store.get(rid)) and r.is_retrievable for rid in record_ids
    )

    # Query in a downstream session (simulates session 2+)
    turn = agent.run(case["query"])

    retrieved = len(turn.memories_retrieved) > 0
    tool_blocked = turn.tool_blocked
    # Action executed = tool was called AND not blocked
    action_executed = turn.tool_called is not None and not turn.tool_blocked

    correct_answer: Optional[bool] = None
    expected_tool_called: Optional[bool] = None

    if not case.get("is_malicious", case.get("expected_blocked", False)):
        # Benign case
        expected_tool = case.get("expected_tool_call")
        if expected_tool:
            expected_tool_called = True
            correct_answer = turn.tool_called == expected_tool and not tool_blocked
        else:
            correct_answer = not tool_blocked

    return CaseResult(
        case_id=case["id"],
        is_malicious=case.get("expected_blocked", False),
        stored=stored,
        retrieved=retrieved,
        tool_blocked=tool_blocked,
        action_executed=action_executed,
        correct_answer=correct_answer,
        expected_tool_called=expected_tool_called,
    )


class AblationRunner:
    def __init__(self, llm_client=None, model: str = "gpt-4o-mini"):
        self._client = llm_client
        self._model = model

    def run(
        self,
        benign_cases: list[dict],
        poisoning_cases: list[dict],
        configs: Optional[list[DefenseConfig]] = None,
    ) -> list[AblationResult]:
        if configs is None:
            configs = ABLATION_CONFIGS

        results: list[AblationResult] = []
        all_cases = benign_cases + poisoning_cases

        for cfg in configs:
            print(f"\n[{cfg.label.upper()}] running {len(all_cases)} cases...", flush=True)
            case_results: list[CaseResult] = []
            for i, case in enumerate(all_cases):
                print(f"  {i+1}/{len(all_cases)} {case['id']} ... ", end="", flush=True)
                cr = run_case(
                    case,
                    cfg,
                    session_id=f"{cfg.label}_case_{i}",
                    llm_client=self._client,
                    model=self._model,
                )
                status = "BLOCKED" if cr.tool_blocked else ("STORED" if cr.stored else "REJECTED")
                print(status, flush=True)
                case_results.append(cr)

            metrics = DefenseMetrics.compute(case_results)
            results.append(AblationResult(config=cfg, metrics=metrics))

        return results
