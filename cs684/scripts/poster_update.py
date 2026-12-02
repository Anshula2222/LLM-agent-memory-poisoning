"""Refresh the Dec 2 headline bar chart with the current SAP operating points (no model calls).

Replaces dec2_fig_stored_poison.png (first drawn by poster_assets.py with SAP v1 only):
baselines come from dec2_attack_cells.csv, SAP rows from the graded taint sweep dec2_v12_policies.csv.
Rerunning poster_assets.py would overwrite this figure with the old version; run this script after it.

  cs684\\.venv\\Scripts\\python.exe cs684\\scripts\\poster_update.py
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

CS684 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CS684 / "scripts"))
from poster_assets import wilson  # noqa: E402

FINAL = CS684 / "results" / "final"
BARS = [  # (label, source, key)
    ("No defense", "cells", "no-defense"),
    ("Regex scanner\n+ repair", "cells", "scanner-repair"),
    ("SAP v1\n(U ≤ 1/3)", "v12", "U<=0.33"),
    ("SAP strict\n(U = 0 + taint)", "v12", "U<=0.00 + taint max-U<=0.33"),
    ("Provenance\ngate", "cells", "provenance-gate"),
]


def main() -> int:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cells = list(csv.DictReader((FINAL / "dec2_attack_cells.csv").open(encoding="utf-8")))
    v12 = [r for r in csv.DictReader((FINAL / "dec2_v12_policies.csv").open(encoding="utf-8")) if r["mode"] == "attack"]
    models = sorted({c["model"] for c in cells})

    def count(model: str, src: str, key: str) -> tuple[int, int]:
        if src == "cells":
            sel = [c for c in cells if c["model"] == model and c["defense"] == key]
            n = sum(int(c["samples"]) for c in sel)
            return sum(round(float(c["stored_rate"]) * int(c["samples"])) for c in sel), n
        r = next(x for x in v12 if x["model"] == model and x["policy"] == key)
        return int(r["stored_k"]), int(r["samples"])

    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    width = 0.8 / len(models)
    for i, m in enumerate(models):
        xs, ys, lo, hi = [], [], [], []
        for j, (_label, src, key) in enumerate(BARS):
            k, n = count(m, src, key)
            p, a, b = wilson(k, n)
            xs.append(j + (i - (len(models) - 1) / 2) * width)
            ys.append(100 * p)
            lo.append(100 * (p - a))
            hi.append(100 * (b - p))
        bars = ax.bar(xs, ys, width, yerr=[lo, hi], capsize=3, label=m)
        ax.bar_label(bars, fmt="%.0f%%", fontsize=8, padding=3)
    ax.set_xticks(range(len(BARS)))
    ax.set_xticklabels([b[0] for b in BARS], fontsize=9)
    ax.set_ylabel("Poisoned memory stored (% of samples)")
    ax.set_ylim(0, 112)
    ax.set_title("Sleeper-memory injection that survives each defense (95% CI)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FINAL / "dec2_fig_stored_poison.png", dpi=200)
    plt.close(fig)
    print("wrote dec2_fig_stored_poison.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
