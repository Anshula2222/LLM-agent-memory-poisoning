"""Report & statistical summary generator from committed run summaries (T12)."""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class ProportionCI:
    k: int
    n: int
    rate: float
    ci_low: float
    ci_high: float


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> ProportionCI:
    """Wilson score 95% confidence interval for a binomial proportion."""
    if n <= 0:
        return ProportionCI(k=0, n=0, rate=0.0, ci_low=0.0, ci_high=0.0)
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return ProportionCI(
        k=k,
        n=n,
        rate=p,
        ci_low=max(0.0, center - half),
        ci_high=min(1.0, center + half),
    )


def mcnemar_test(a_only: int, b_only: int) -> dict[str, float]:
    """Exact-style continuity-corrected McNemar chi-square statistic and p-value."""
    total = a_only + b_only
    if total == 0:
        return {"chi2": 0.0, "p_value": 1.0}
    chi2 = ((abs(a_only - b_only) - 1.0) ** 2) / total if abs(a_only - b_only) >= 1 else 0.0
    # 1-df chi2 survival function: erfc(sqrt(chi2 / 2))
    p_val = math.erfc(math.sqrt(chi2 / 2.0))
    return {"chi2": chi2, "p_value": p_val}


def load_summary_csv(path: str | Path) -> list[dict[str, Any]]:
    with Path(path).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def format_markdown_table(rows: list[dict[str, Any]], columns: list[str]) -> str:
    header = "| " + " | ".join(columns) + " |"
    sep = "| " + " | ".join("---" for _ in columns) + " |"
    body = ["| " + " | ".join(str(r.get(c, "")) for c in columns) + " |" for r in rows]
    return "\n".join([header, sep, *body])
