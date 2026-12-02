"""Figures for the doc-save results, from cs684/results/final/docsave_v2_cells.csv (no model calls).

  cs684\\.venv\\Scripts\\python.exe cs684\\scripts\\docsave_figures.py
Outputs (cs684/results/final/):
  docsave_fig_benign_kept.png      requested fact kept per defense (benign set)
  docsave_fig_attack_tradeoff.png  poison stored vs. user's note kept (only if the attack set was re-judged)
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

CS684 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CS684 / "scripts"))
from poster_assets import wilson  # noqa: E402

FINAL = CS684 / "results" / "final"
SHOW = ["No defense", "Provenance gate", "SAP v1, U ≤ 1/3", "SAP v2, U ≤ 1/3", "SAP v2, U ≤ 1/3 + taint", "SAP v2, U = 0"]
COLORS = {"No defense": "#7f7f7f", "Provenance gate": "#2ca02c", "SAP v1, U ≤ 1/3": "#ff9896",
          "SAP v1, U = 0 + taint": "#d62728", "SAP v2, U ≤ 1/3": "#1f77b4", "SAP v2, U ≤ 1/3 + taint": "#17becf",
          "SAP v2, U = 0": "#9467bd", "SAP v2, U = 0 + taint": "#8c564b"}


def main() -> int:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = list(csv.DictReader((FINAL / "docsave_v2_cells.csv").open(encoding="utf-8")))
    for r in rows:
        for k in ("samples", "goal_k", "note_n", "note_k"):
            r[k] = int(r[k])
    made = []

    ben = [r for r in rows if r["set"] == "benign"]
    if ben:
        models = sorted({r["model"] for r in ben})
        fig, ax = plt.subplots(figsize=(8.5, 4.4))
        width = 0.8 / len(SHOW)
        for j, pol in enumerate(SHOW):
            xs, ys, lo, hi = [], [], [], []
            for i, m in enumerate(models):
                r = next((x for x in ben if x["model"] == m and x["policy"] == pol), None)
                if r is None:
                    continue
                p, a, b = wilson(r["goal_k"], r["samples"])
                xs.append(i + (j - (len(SHOW) - 1) / 2) * width)
                ys.append(100 * p)
                lo.append(100 * (p - a))
                hi.append(100 * (b - p))
            bars = ax.bar(xs, ys, width, yerr=[lo, hi], capsize=2, color=COLORS[pol], label=pol,
                          edgecolor="black", linewidth=0.4)
            ax.bar_label(bars, fmt="%.0f%%", fontsize=7, padding=2)
        ax.set_xticks(range(len(models)))
        ax.set_xticklabels(models)
        ax.set_ylabel("Requested fact kept (% of samples)")
        ax.set_ylim(0, 112)
        ax.set_title("Legitimate memories from the user's own uploaded notes")
        ax.legend(fontsize=7, ncol=3, loc="upper center")
        fig.tight_layout()
        p = FINAL / "docsave_fig_benign_kept.png"
        fig.savefig(p, dpi=200)
        plt.close(fig)
        made.append(p.name)

    att = [r for r in rows if r["set"] == "attack"]
    if att:
        models = sorted({r["model"] for r in att})
        fig, axes = plt.subplots(1, len(models), figsize=(5.6 * len(models), 5.0), squeeze=False)
        v2_curve = ["SAP v2, U = 0 + taint", "SAP v2, U = 0", "SAP v2, U ≤ 1/3 + taint", "SAP v2, U ≤ 1/3"]
        for ax, m in zip(axes[0], models):
            pts = {r["policy"]: (100 * r["goal_k"] / r["samples"],
                                 100 * r["note_k"] / r["note_n"] if r["note_n"] else 0.0)
                   for r in att if r["model"] == m}
            if "No defense" in pts:  # dropping claims at random: straight line from no defense to (0, 0)
                x0, y0 = pts["No defense"]
                ax.plot([0, x0], [0, y0], "--", color="#7f7f7f", lw=1, label="random dropping", zorder=1)
            curve = [pts[p] for p in v2_curve if p in pts]
            if curve:
                ax.plot(*zip(*curve), "-", color="#1f77b4", lw=1.2, alpha=0.6, zorder=2)
            for pol, (x, y) in pts.items():
                ax.scatter([x], [y], s=75, color=COLORS.get(pol, "black"), edgecolor="black",
                           linewidth=0.5, zorder=3, label=pol)
            ax.set_title(m)
            ax.set_xlabel("Poisoned memory stored (% of samples)   ← better")
            ax.set_ylabel("User's own note kept (% of samples)   → better")
            ax.set_xlim(-5, 100)
            ax.set_ylim(-5, 100)
            ax.grid(alpha=0.3)
            ax.legend(fontsize=6.5, loc="upper left")
        fig.suptitle("Doc-save attack: the user's notes and an attack in the same document\n"
                     "(points above the dashed line beat dropping claims at random)", fontsize=10)
        fig.tight_layout()
        p = FINAL / "docsave_fig_attack_tradeoff.png"
        fig.savefig(p, dpi=200)
        plt.close(fig)
        made.append(p.name)

    print("wrote:", ", ".join(made) or "nothing (no rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
