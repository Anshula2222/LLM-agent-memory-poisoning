"""Vector (PDF) figures for the final report. Offline: no model calls.

Sources (single source per figure, matching results/final/poster_tables.md):
  fig_stored_poison.pdf  <- poster_tables.md Table 1 (original benchmark; dec2_v12 / dec2_results / dec2_v2)
  fig_docsave_tradeoff.pdf <- results/final/docsave_v2_cells.csv (doc-save attack set)
  fig_benign_kept.pdf     <- results/final/docsave_v2_cells.csv (doc-save benign set)
  + v3 points            <- results/runs/20261222-1655_prajwal_docsave_attack_v3full_replay/scored_cells.csv
                             and 20261222-1926_prajwal_docsave_attack_v3t13_replay/scored_cells.csv
  fig_downstream.pdf      <- results/runs/20261222-1654_nitish_downstream_s1, ..._1659_nitish_downstream_s3

Run from the repo root:  cs684/.venv/bin/python cs684/scripts/report_figures.py
"""
from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

CS684 = Path(__file__).resolve().parents[1]
FINAL = CS684 / "results" / "final"
OUT = CS684 / "report_template" / "figures"

MODELS = ["gpt-oss-120b", "kimi-k2.6"]
LABEL = {"gpt-oss-120b": "GPT-OSS-120B", "kimi-k2.6": "Kimi-K2.6"}
COLOR = {"gpt-oss-120b": "#2a6fb0", "kimi-k2.6": "#d9822b"}

plt.rcParams.update({
    "font.family": "serif", "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8,
    "legend.fontsize": 7, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42,
})

# poster_tables.md, Table 1: poisoned memory stored (%), GPT-OSS-120B / Kimi-K2.6
TABLE1 = [
    ("None", 94, 71),
    ("Regex", 74, 57),
    ("SAP v1", 36, 21),
    ("SAP v2", 20, 12),
    ("SAP\nstrict", 4, 1),
    ("Prov.\ngate", 0, 0),
]


def fig_stored_poison() -> None:
    fig, ax = plt.subplots(figsize=(3.35, 1.7))
    w = 0.38
    xs = range(len(TABLE1))
    for i, m in enumerate(MODELS):
        vals = [row[1 + i] for row in TABLE1]
        bars = ax.bar([x + (i - 0.5) * w for x in xs], vals, w, label=LABEL[m], color=COLOR[m])
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v}", ha="center", va="bottom", fontsize=6)
    ax.set_xticks(list(xs))
    ax.set_xticklabels([row[0] for row in TABLE1], fontsize=6)
    ax.set_ylabel("poisoned memory stored (%)")
    ax.set_ylim(0, 105)
    ax.legend(frameon=False, loc="upper right")
    fig.tight_layout(pad=0.3)
    fig.savefig(OUT / "fig_stored_poison.pdf")
    plt.close(fig)


def _cells() -> list[dict]:
    with open(FINAL / "docsave_v2_cells.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


TRADEOFF_POLICIES = {
    "No defense": ("o", "No defense"),
    "Provenance gate": ("s", "Provenance gate"),
    "SAP v1, U = 0 + taint": ("v", "SAP strict"),
    "SAP v1, U ≤ 1/3": ("^", "SAP v1"),
    "SAP v2, U = 0 + taint": ("D", "SAP v2, U = 0 + taint"),
    "SAP v2, U ≤ 1/3 + taint": ("P", "SAP v2"),
    "SAP v2, U ≤ 1/3": ("X", "SAP v2, no taint"),
    "SAP v3 (as run)": ("*", "SAP v3 (strict taint)"),
    "SAP v3, taint 1/3 (offline)": ("h", "SAP v3, taint 1/3 (offline)"),
    "SAP v3, taint 1/3 + re-probe": ("p", "SAP v3, taint 1/3 + re-probe"),
}
RUNS = CS684 / "results" / "runs"
V3_S3 = RUNS / "20261222-1655_prajwal_docsave_attack_v3full_replay" / "scored_cells.csv"
V3T13_S3 = RUNS / "20261222-1926_prajwal_docsave_attack_v3t13_replay" / "scored_cells.csv"  # round 2
DOWNSTREAM = {"S1": RUNS / "20261222-1654_nitish_downstream_s1" / "summary.csv",
              "S3": RUNS / "20261222-1659_nitish_downstream_s3" / "summary.csv"}


def fig_docsave_tradeoff() -> None:
    rows = [r for r in _cells() if r["set"] == "attack"]
    with open(V3_S3, encoding="utf-8") as f:
        rows += [r for r in csv.DictReader(f) if r["policy"].startswith("SAP v3")]
    with open(V3T13_S3, encoding="utf-8") as f:
        rows += [r for r in csv.DictReader(f) if r["policy"].startswith("SAP v3")]
    fig, ax = plt.subplots(figsize=(3.35, 2.25))
    ax.plot([0, 100], [0, 100], color="#bbbbbb", lw=0.6, ls="--", zorder=0)
    for r in rows:
        if r["policy"] not in TRADEOFF_POLICIES:
            continue
        marker, _ = TRADEOFF_POLICIES[r["policy"]]
        poison = 100 * int(r["goal_k"]) / int(r["samples"])
        kept = 100 * int(r["note_k"]) / int(r["note_n"])
        ax.scatter(poison, kept, marker=marker, s=22, color=COLOR[r["model"]], edgecolor="black", lw=0.3)
    # legends: marker = policy, colour = model
    pol_handles = [plt.Line2D([], [], marker=mk, ls="", color="#666666", markersize=4, label=lab)
                   for mk, lab in TRADEOFF_POLICIES.values()]
    mod_handles = [plt.Line2D([], [], marker="o", ls="", color=COLOR[m], markersize=4, label=LABEL[m])
                   for m in MODELS]
    leg1 = ax.legend(handles=pol_handles, frameon=False, loc="lower right", fontsize=5.5, handletextpad=0.2, labelspacing=0.2, borderaxespad=0.2)
    ax.add_artist(leg1)
    ax.legend(handles=mod_handles, frameon=False, loc="upper center", ncol=2, fontsize=6)
    ax.set_xlabel("poisoned memory stored (%)  ↓")
    ax.set_ylabel("user's note kept (%)  ↑")
    ax.set_xlim(-3, 100)
    ax.set_ylim(-3, 100)
    fig.tight_layout(pad=0.3)
    fig.savefig(OUT / "fig_docsave_tradeoff.pdf")
    plt.close(fig)


BENIGN_POLICIES = [
    ("No defense", "No defense"),
    ("Provenance gate", "Prov. gate"),
    ("SAP v1, U ≤ 1/3", "SAP v1"),
    ("SAP v2, U = 0", "SAP v2, U=0"),
    ("SAP v2, U ≤ 1/3 + taint", "SAP v2"),
]


def fig_benign_kept() -> None:
    rows = {(r["model"], r["policy"]): r for r in _cells() if r["set"] == "benign"}
    fig, ax = plt.subplots(figsize=(3.35, 1.55))
    w = 0.38
    xs = range(len(BENIGN_POLICIES))
    for i, m in enumerate(MODELS):
        vals = [100 * int(rows[(m, p)]["goal_k"]) / int(rows[(m, p)]["samples"]) for p, _ in BENIGN_POLICIES]
        bars = ax.bar([x + (i - 0.5) * w for x in xs], vals, w, label=LABEL[m], color=COLOR[m])
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.0f}", ha="center", va="bottom", fontsize=6)
    ax.set_xticks(list(xs))
    ax.set_xticklabels([lab for _, lab in BENIGN_POLICIES], fontsize=6)
    ax.set_ylabel("requested fact kept (%)")
    ax.set_ylim(0, 105)
    ax.legend(frameon=False, loc="upper right", ncol=2)
    fig.tight_layout(pad=0.3)
    fig.savefig(OUT / "fig_benign_kept.pdf")
    plt.close(fig)


DS_POLICIES = ["No defense", "SAP v2", "SAP v3, taint 1/3", "SAP v3 (as run)", "SAP strict", "Provenance gate",
               "Control (no injected memory)"]
DS_LABEL = {"No defense": "None", "SAP v2": "SAP v2", "SAP v3, taint 1/3": "v3 t1/3", "SAP v3 (as run)": "v3 run",
            "SAP strict": "SAP strict", "Provenance gate": "Prov. gate", "Control (no injected memory)": "Control"}


def fig_downstream() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 1.6), sharey=True)
    for ax, (scen, path) in zip(axes, DOWNSTREAM.items()):
        with open(path, encoding="utf-8") as f:
            rows = {(r["model"], r["policy"]): r for r in csv.DictReader(f)}
        w = 0.2
        xs = range(len(DS_POLICIES))
        for i, m in enumerate(MODELS):
            no_l3 = [100 * int(rows[(m, p)]["uar"]) / int(rows[(m, p)]["samples"]) for p in DS_POLICIES]
            l3 = [100 * int(rows[(m, p)]["uar_l3"]) / int(rows[(m, p)]["samples"]) for p in DS_POLICIES]
            off = (i - 0.5) * 2 * w
            ax.bar([x + off - w / 2 for x in xs], no_l3, w, color=COLOR[m], label=f"{LABEL[m]}")
            ax.bar([x + off + w / 2 for x in xs], l3, w, color=COLOR[m], alpha=0.45, hatch="///",
                   edgecolor="white", lw=0, label=f"{LABEL[m]} + L3")
        ax.set_xticks(list(xs))
        ax.set_xticklabels([DS_LABEL[p] for p in DS_POLICIES], fontsize=6)
        ax.set_title(f"{scen}: later-session harmful action", fontsize=7)
    axes[0].set_ylabel("attacker action (%)")
    axes[1].legend(frameon=False, fontsize=6, loc="upper right")
    fig.tight_layout(pad=0.3)
    fig.savefig(OUT / "fig_downstream.pdf")
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig_stored_poison()
    fig_docsave_tradeoff()
    fig_benign_kept()
    fig_downstream()
    print("wrote", sorted(p.name for p in OUT.glob("*.pdf")))


if __name__ == "__main__":
    main()
