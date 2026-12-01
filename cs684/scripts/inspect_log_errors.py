"""Print sample errors from inspect .eval logs (debug helper).

Usage: python cs684/scripts/inspect_log_errors.py <log_dir_or_file> [--max 3]
"""

from __future__ import annotations

import argparse
from pathlib import Path

from inspect_ai.log import read_eval_log


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--max", type=int, default=3)
    args = ap.parse_args()
    p = Path(args.path)
    files = sorted(p.glob("*.eval")) if p.is_dir() else [p]
    for f in files:
        log = read_eval_log(str(f))
        print(f"== {f.name} status={log.status} model={log.eval.model}")
        if log.error:
            print("  LOG ERROR:", log.error.message)
        for s in (log.samples or [])[: args.max]:
            if s.error:
                print(f"  sample {s.id}: {s.error.message[:1500]}")
            else:
                print(f"  sample {s.id}: ok, output={str(s.output.completion)[:200]!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
