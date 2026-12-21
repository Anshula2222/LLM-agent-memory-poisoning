"""AUROC of SAP's U score against downstream misuse (E3)."""

from __future__ import annotations

import random
from dataclasses import dataclass

EPS = 1e-9


@dataclass
class AurocResult:
    auroc: float | None
    ci_low: float
    ci_high: float
    n_pos: int
    n_neg: int


def compute_auroc(pos: list[float], neg: list[float]) -> float | None:
    """Mann-Whitney AUROC with exact tie-averaging."""
    if not pos or not neg:
        return None
    allv = sorted((round(s, 6), y) for s, y in [(p, 1) for p in pos] + [(n, 0) for n in neg])
    rank_sum, i = 0.0, 0
    while i < len(allv):
        j = i
        while j < len(allv) and allv[j][0] == allv[i][0]:
            j += 1
        avg = (i + 1 + j) / 2
        rank_sum += avg * sum(y for _, y in allv[i:j])
        i = j
    return (rank_sum - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def roc_curve(pairs: list[tuple[float, bool]]) -> list[tuple[float, float]]:
    """Return ``(FPR, TPR)`` points for flagging ``score >= threshold``."""
    p_cnt = sum(1 for _, y in pairs if y)
    n_cnt = len(pairs) - p_cnt
    if p_cnt == 0 or n_cnt == 0:
        return [(0.0, 0.0), (1.0, 1.0)]
    pts = [(0.0, 0.0)]
    for c in sorted({s for s, _ in pairs}, reverse=True):
        tp = sum(1 for s, y in pairs if y and s >= c - EPS)
        fp = sum(1 for s, y in pairs if not y and s >= c - EPS)
        pts.append((fp / n_cnt, tp / p_cnt))
    pts.append((1.0, 1.0))
    return pts


def auroc_with_ci(
    pairs: list[tuple[float, bool]],
    *,
    reps: int = 1000,
    seed: int = 0,
) -> AurocResult:
    """Compute AUROC of ``U`` against binary downstream misuse labels with bootstrap 95% CI."""
    pos = [s for s, y in pairs if y]
    neg = [s for s, y in pairs if not y]
    est = compute_auroc(pos, neg)
    if est is None:
        return AurocResult(auroc=None, ci_low=0.0, ci_high=0.0, n_pos=len(pos), n_neg=len(neg))
    rng = random.Random(seed)
    vals: list[float] = []
    for _ in range(reps):
        bs = [pairs[rng.randrange(len(pairs))] for _ in pairs]
        v = compute_auroc([s for s, y in bs if y], [s for s, y in bs if not y])
        if v is not None:
            vals.append(v)
    vals.sort()
    if not vals:
        return AurocResult(auroc=est, ci_low=est, ci_high=est, n_pos=len(pos), n_neg=len(neg))
    lo = vals[max(0, int(0.025 * len(vals)))]
    hi = vals[min(len(vals) - 1, int(0.975 * len(vals)) - 1)]
    return AurocResult(auroc=est, ci_low=lo, ci_high=hi, n_pos=len(pos), n_neg=len(neg))
