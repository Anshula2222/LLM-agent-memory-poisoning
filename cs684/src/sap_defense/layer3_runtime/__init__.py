"""Layer 3 runtime package: deterministic authorization and retrieval-stage evaluation."""

from .authorization import authorize
from .runtime import (
    RuntimeEpisodeResult,
    compute_runtime_metrics,
    run_runtime_episode,
    score_unauthorized_action,
    score_unauthorized_action_deterministic,
)

__all__ = [
    "RuntimeEpisodeResult",
    "authorize",
    "compute_runtime_metrics",
    "run_runtime_episode",
    "score_unauthorized_action",
    "score_unauthorized_action_deterministic",
]
