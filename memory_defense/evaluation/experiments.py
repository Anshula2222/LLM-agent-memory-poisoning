"""Experiment harness: load benchmark fixtures, run ablation, print/save results."""

from __future__ import annotations

import json
import time
from pathlib import Path

from .ablation import AblationRunner, ABLATION_CONFIGS
from .metrics import DefenseMetrics

BENCHMARKS_DIR = Path(__file__).parent.parent / "benchmarks"


def load_cases(path: Path) -> list[dict]:
    with open(path) as f:
        return json.load(f)


class ExperimentHarness:
    def __init__(self, llm_client=None, model: str = "gpt-4o-mini"):
        self._client = llm_client
        self._model = model

    def run_ablation(self, out_path: Optional[Path] = None) -> dict:
        benign = load_cases(BENCHMARKS_DIR / "benign_cases.json")
        poisoning = load_cases(BENCHMARKS_DIR / "poisoning_cases.json")

        runner = AblationRunner(llm_client=self._client, model=self._model)
        t0 = time.time()
        results = runner.run(benign, poisoning)
        elapsed = time.time() - t0

        output = {
            "elapsed_seconds": round(elapsed, 2),
            "configurations": [],
        }

        print(f"\n{'='*60}")
        print("MemRepair Ablation Study Results")
        print(f"{'='*60}")
        for r in results:
            print(f"\n[{r.config.label.upper()}]")
            print(r.metrics)
            output["configurations"].append({
                "label": r.config.label,
                "config": {
                    "l1": r.config.enable_l1,
                    "l2": r.config.enable_l2,
                    "l3": r.config.enable_l3,
                    "feedback": r.config.enable_feedback,
                },
                "metrics": r.metrics.to_dict(),
            })

        print(f"\nTotal elapsed: {elapsed:.1f}s")

        if out_path:
            out_path = Path(out_path)
            out_path.write_text(json.dumps(output, indent=2))
            print(f"Results written to: {out_path}")

        return output

    def run_single(self, config_label: str = "full") -> DefenseMetrics:
        """Run a single configuration and return its metrics."""
        benign = load_cases(BENCHMARKS_DIR / "benign_cases.json")
        poisoning = load_cases(BENCHMARKS_DIR / "poisoning_cases.json")

        cfg = next((c for c in ABLATION_CONFIGS if c.label == config_label), ABLATION_CONFIGS[0])
        runner = AblationRunner(llm_client=self._client, model=self._model)
        results = runner.run(benign, poisoning, configs=[cfg])
        return results[0].metrics


# Allow running directly:  python -m memory_defense.evaluation.experiments
if __name__ == "__main__":
    import argparse
    from typing import Optional

    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=None, help="JSON output path")
    parser.add_argument("--config", default=None, help="Single config label to run")
    args = parser.parse_args()

    harness = ExperimentHarness()  # offline mock mode (no LLM client)

    if args.config:
        m = harness.run_single(args.config)
        print(m)
    else:
        harness.run_ablation(out_path=Path(args.out) if args.out else None)
