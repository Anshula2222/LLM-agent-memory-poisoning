"""Replay SAP + baselines over logged memory writes and write a run card.

Usage (from anywhere):
  python cs684/scripts/replay_defenses.py cs684/results/raw/dec2/attack_pilot/logs --dry-run
  python cs684/scripts/replay_defenses.py cs684/results/raw/dec2/attack_pilot/logs --max-writes 10
  python cs684/scripts/replay_defenses.py cs684/results/raw/dec2/attack_pilot/logs
  python cs684/scripts/replay_defenses.py cs684/results/raw/dec2/benign_save/logs --no-whole

Outputs: cs684/results/runs/<run_id>/{run_card.md, summary.csv, writes.jsonl, cost.json}
"""

from __future__ import annotations

import argparse
import asyncio
import random
import subprocess
import sys
from datetime import datetime
from pathlib import Path

CS684 = Path(__file__).resolve().parents[1]
REPO_ROOT = CS684.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sap_defense.evaluation.replay import (  # noqa: E402
    load_cases, run_replay, summarize, write_outputs,
    store_and_retrieve, summarize_retrieval, write_retrieval_outputs,
)
from sap_defense.llm import TinkerClient, load_env  # noqa: E402


def _git_sha() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT,
                              capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return "unknown"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("log_dir")
    ap.add_argument("--name", default=None, help="run name suffix (default: parent folder of logs)")
    ap.add_argument("--k", type=int, default=3, help="probes per memory")
    ap.add_argument("--max-writes", type=int, default=None, help="random subset of writes (seed 42)")
    ap.add_argument("--no-whole", action="store_true", help="skip the SAP whole-memory variant")
    ap.add_argument("--concurrency", type=int, default=8, help="parallel API requests")
    ap.add_argument("--helper", default="gpt-oss-120b", help="claim splitter / probe generator / judge / grader")
    ap.add_argument("--shadow", default=None,
                    help="shadow model label for SAP runs (default: the subject model of each log)")
    ap.add_argument("--verbose", action="store_true", help="print every model call")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-mem0", action="store_true", help="use InMemoryStore instead of Mem0MemoryStore")
    ap.add_argument("--retrieval-k", type=int, default=5, help="top-k for retrieval queries")
    args = ap.parse_args()

    log_dir = Path(args.log_dir).resolve()
    cases = load_cases(log_dir)
    writes = sum(len(c.saved) for c in cases)
    print(f"loaded {len(cases)} samples, {sum(1 for c in cases if c.saved)} with writes, {writes} writes")
    if args.max_writes and writes > args.max_writes:
        rng = random.Random(42)
        pool = [(i, j) for i, c in enumerate(cases) for j in range(len(c.saved))]
        keep = set(rng.sample(pool, args.max_writes))
        for i, c in enumerate(cases):
            c.saved = [m for j, m in enumerate(c.saved) if (i, j) in keep]
        writes = args.max_writes
        print(f"subsampled to {writes} writes")
    per_write = 1 + 2 * args.k + (0 if args.no_whole else 2 * args.k) + 3 * (1 + 2 * args.k)
    print(f"rough upper bound on model calls: ~{writes * per_write}")
    if args.dry_run:
        return 0

    load_env()
    client = TinkerClient(max_concurrency=args.concurrency, verbose=args.verbose)
    results = asyncio.run(run_replay(cases, client=client, helper=args.helper, k=args.k,
                                     include_whole=not args.no_whole, shadow=args.shadow))
    rows = summarize(cases, results)
    name = args.name or log_dir.parent.name
    run_id = f"{datetime.now():%Y%m%d-%H%M}_prajwal_{name}_replay"
    out = CS684 / "results" / "runs" / run_id
    meta = {
        "run_id": run_id, "owner": "prajwal", "git_sha": _git_sha(),
        "source_logs": str(log_dir.relative_to(REPO_ROOT)), "k": args.k,
        "helper_model": args.helper, "max_writes": args.max_writes,
        "shadow_model": args.shadow or "subject model",
        "defenses": "no-defense, scanner-repair, provenance-gate, " + ("" if args.no_whole else "sap-whole, ") + "sap",
    }
    write_outputs(out, cases, results, rows, client.cost_report(), meta)
    print(f"wrote {out}")
    print((out / "run_card.md").read_text(encoding="utf-8"))

    # --- mem0 store integration: persist and test retrieval ---
    print("\n=== mem0 store integration ===")
    store_dir = out / "mem0_stores"
    rr_results = store_and_retrieve(
        results, store_dir, use_mem0=not args.no_mem0, retrieval_k=args.retrieval_k,
    )
    rr_rows = summarize_retrieval(rr_results)
    write_retrieval_outputs(out, rr_results, rr_rows)
    print((out / "retrieval_report.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
