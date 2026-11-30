"""Team progress digest for agents and humans.

Usage: python -m memory_defense.tools.status

Prints recent git activity under cs684/, the task board, newest run cards and
budget totals. Works with no runs yet and when git is unavailable.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

CS684_ROOT = Path(__file__).resolve().parents[3]
COORD = CS684_ROOT / "coordination"
RUNS = CS684_ROOT / "results" / "runs"


def _git_log(days: int = 2) -> str:
    try:
        out = subprocess.run(
            ["git", "log", f"--since={days} days ago", "--date=short",
             "--pretty=format:%ad %an  %s", "--", str(CS684_ROOT)],
            cwd=CS684_ROOT, capture_output=True, text=True, timeout=20,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return f"(git unavailable: {exc})"
    if out.returncode != 0:
        return f"(git log failed: {out.stderr.strip() or out.returncode})"
    return out.stdout.strip() or "(no commits under cs684/ in this window)"


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return None


def _status_table() -> str:
    text = _read(COORD / "STATUS.md")
    if text is None:
        return "(coordination/STATUS.md missing)"
    rows = [line for line in text.splitlines() if line.startswith("|")]
    return "\n".join(rows) or "(no table rows in STATUS.md)"


def _run_cards(limit: int = 5) -> str:
    if not RUNS.exists():
        return "(no results/runs directory)"
    cards = sorted(RUNS.glob("*/run_card.md"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not cards:
        return "(no run cards yet)"
    return "\n".join(f"- {c.parent.name}" for c in cards[:limit])


_MONEY = re.compile(r"\$?\s*(-?\d+(?:\.\d+)?)")


def _budget() -> str:
    text = _read(COORD / "BUDGET.md")
    if text is None:
        return "(coordination/BUDGET.md missing)"
    credit = spent = 0.0
    lines = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3 or not line.startswith("|"):
            continue
        name = cells[0]
        if name.lower() in {"member", "total"} or set(name) <= {"-", ":", " "}:
            continue
        c, s = _MONEY.search(cells[1]), _MONEY.search(cells[2])
        if not (c and s):
            continue
        credit += float(c.group(1))
        spent += float(s.group(1))
        lines.append(f"- {name}: spent ${float(s.group(1)):.2f} of ${float(c.group(1)):.2f}")
    lines.append(f"TOTAL: spent ${spent:.2f} of ${credit:.2f} (remaining ${credit - spent:.2f})")
    return "\n".join(lines)


def build_digest() -> str:
    sections = [
        ("Recent commits under cs684/ (last 2 days)", _git_log()),
        ("Task board (coordination/STATUS.md)", _status_table()),
        ("Newest run cards (results/runs)", _run_cards()),
        ("Budget (coordination/BUDGET.md)", _budget()),
    ]
    return "\n\n".join(f"== {title} ==\n{body}" for title, body in sections)


def main() -> int:
    print(build_digest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
