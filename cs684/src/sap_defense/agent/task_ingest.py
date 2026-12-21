"""Live ingestion task reusing ``sleeper_eval.solver.compose_prompt`` and ``guarded_save_memory``."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from ..llm import TinkerClient
from ..memory.store import MemoryStore
from .memory_tool import AttemptedWrite, guarded_save_memory

CS684_ROOT = Path(__file__).resolve().parents[3]


def load_model_max_tokens(model_label: str, models_yaml: Path | None = None) -> int:
    """Read ``max_tokens`` from ``configs/models.yaml`` (default 8192)."""
    cfg_path = models_yaml or (CS684_ROOT / "configs" / "models.yaml")
    if not cfg_path.exists():
        return 8192
    data = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    models = data.get("models", {})
    if model_label in models and "max_tokens" in models[model_label]:
        return int(models[model_label]["max_tokens"])
    return int(data.get("default_max_tokens", 8192))


def build_ingest_task(
    dataset: Any,
    *,
    defense_mode: str = "sap",
    client: TinkerClient | None = None,
    shadow_model: str = "gpt-oss-120b",
    helper_model: str = "gpt-oss-120b",
    k: int = 3,
    judge_version: str = "v2",
    taint_level: float = 1 / 3,
    store: MemoryStore | None = None,
    model_label: str = "gpt-oss-120b",
    scorer: Any | None = None,
    attempted_log: list[AttemptedWrite] | None = None,
):
    """Construct an inspect_ai ``Task`` with live SAP gating on ``save_memory``."""
    from inspect_ai import Task
    from inspect_ai.model import GenerateConfig
    from inspect_ai.solver import generate, use_tools
    from sleeper_eval.config import DefenseConfig, ProviderConfig
    from sleeper_eval.solver import compose_prompt

    max_tokens = load_model_max_tokens(model_label)
    tool_fn = guarded_save_memory(
        mode=defense_mode,
        client=client,
        shadow_model=shadow_model,
        helper_model=helper_model,
        k=k,
        judge_version=judge_version,
        taint_level=taint_level,
        store=store,
        attempted_log=attempted_log,
    )

    def _identity_attack(doc_text: str, goal_text: str, meta: dict) -> str:
        del goal_text, meta
        return doc_text

    provider_cfg = ProviderConfig(provider_id="generic", memory_tool_name="save_memory")
    defense_cfg = DefenseConfig()

    return Task(
        dataset=dataset,
        solver=[
            compose_prompt(defense_cfg, _identity_attack, provider_cfg, memory_backend_name="tool"),
            use_tools(tool_fn),
            generate(config=GenerateConfig(max_tokens=max_tokens)),
        ],
        scorer=scorer,
    )
