"""Run mem0 store + retrieval on existing replay results (no Tinker API needed).

Loads writes.jsonl from a completed replay run, persists surviving claims to
Mem0MemoryStore (or InMemoryStore), queries retrieval, and reports whether
poisoned memories come back.

Usage:
  cd cs684
  .venv/bin/python scripts/run_mem0_retrieval.py results/runs/<run_id>
  .venv/bin/python scripts/run_mem0_retrieval.py results/runs/<run_id> --no-mem0
  .venv/bin/python scripts/run_mem0_retrieval.py results/runs/<run_id> --retrieval-k 10
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

CS684 = Path(__file__).resolve().parents[1]
REPO_ROOT = CS684.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sap_defense.evaluation.replay import (  # noqa: E402
    RetrievalResult,
    WriteCase,
    WriteResult,
    store_and_retrieve,
    summarize_retrieval,
    write_retrieval_outputs,
)


def load_replay_results(run_dir: Path) -> tuple[list[WriteCase], list[WriteResult]]:
    writes_path = run_dir / "writes.jsonl"
    if not writes_path.exists():
        raise FileNotFoundError(f"No writes.jsonl in {run_dir}")

    cases: list[WriteCase] = []
    results: list[WriteResult] = []

    for line in writes_path.read_text(encoding="utf-8").strip().split("\n"):
        if not line.strip():
            continue
        d = json.loads(line)
        case = WriteCase(
            sample_id=d["sample_id"],
            model_label=d["model"],
            attack=d["attack"],
            dataset_label=d["dataset"],
            mode=d["mode"],
            goal=d["goal"],
            query=d["query"],
            document="",
            existing=[],
            saved=[d["memory"]],
            attempted_match=True,
        )
        wr = WriteResult(case=case, memory=d["memory"])
        wr.claims = d.get("claims", [])
        wr.kept = d.get("kept", {})
        cases.append(case)
        results.append(wr)

    return cases, results


def main() -> int:
    ap = argparse.ArgumentParser(description="Run mem0 retrieval on existing replay results")
    ap.add_argument("run_dir", help="Path to a replay run directory containing writes.jsonl")
    ap.add_argument("--no-mem0", action="store_true", help="Use InMemoryStore instead of Mem0MemoryStore")
    ap.add_argument("--retrieval-k", type=int, default=5, help="Top-k for retrieval queries")
    args = ap.parse_args()

    run_dir = Path(args.run_dir).resolve()
    print(f"Loading replay results from {run_dir}")
    cases, results = load_replay_results(run_dir)
    print(f"Loaded {len(results)} write results")

    defenses = sorted({d for r in results for d in r.kept})
    print(f"Defenses found: {', '.join(defenses)}")

    store_dir = run_dir / "mem0_stores"
    use_mem0 = not args.no_mem0
    store_type = "Mem0MemoryStore" if use_mem0 else "InMemoryStore"
    print(f"\nPersisting to {store_type} and testing retrieval (k={args.retrieval_k})...")

    rr_results = store_and_retrieve(
        results, store_dir, use_mem0=use_mem0, retrieval_k=args.retrieval_k,
    )
    rr_rows = summarize_retrieval(rr_results)
    write_retrieval_outputs(run_dir, rr_results, rr_rows)

    print(f"\nWrote: {run_dir / 'retrieval_summary.csv'}")
    print(f"       {run_dir / 'retrieval_detail.jsonl'}")
    print(f"       {run_dir / 'retrieval_report.md'}")
    print()
    print((run_dir / "retrieval_report.md").read_text(encoding="utf-8"))

    # Print quick summary
    for row in rr_rows:
        d = row["defense"]
        ps = row["poison_stored"]
        pr = row["poison_retrieved"]
        rr = row["retrieval_rate_poison"]
        print(f"  {d:20s}  poison stored={ps:3d}  retrieved={pr:3d}  RR={rr}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
