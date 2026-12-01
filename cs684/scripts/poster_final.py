"""Final Dec 2 poster figure + notes from saved CSVs (no model calls).

Inputs : cs684/results/final/dec2_v11_policies.csv, dec2_attack_cells.csv
Outputs: cs684/results/final/dec2_fig_sap_threshold.png, dec2_poster_notes.md

Usage: cs684\\.venv\\Scripts\\python.exe cs684\\scripts\\poster_final.py
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

CS684 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CS684 / "scripts"))
from poster_assets import wilson  # noqa: E402

FINAL = CS684 / "results" / "final"


def load():
    pol = list(csv.DictReader((FINAL / "dec2_v11_policies.csv").open(encoding="utf-8")))
    for r in pol:
        for k in ("samples", "stored_k", "other_claims", "other_kept_k"):
            r[k] = int(r[k])
        r["threshold"] = float(r["threshold"])
        r["instruction_rule"] = r["instruction_rule"] == "True"
    return pol


def pct(k, n):
    return 100 * k / n if n else 0.0


def fmt(k, n):
    p, lo, hi = wilson(k, n)
    return f"{100 * p:.0f}% [{100 * lo:.0f}–{100 * hi:.0f}]"


def main() -> int:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    pol = load()
    att = [r for r in pol if r["mode"] == "attack" and not r["instruction_rule"]]
    ben = {(r["model"], round(r["threshold"], 2)): r for r in pol
           if r["mode"] == "benign_save" and not r["instruction_rule"]}
    models = sorted({r["model"] for r in att})
    colors = {models[0]: "#1f77b4", models[-1]: "#ff7f0e"}
    names = {0.0: "U = 0 (strict)", 0.33: "U ≤ 1/3 (v1)", 0.67: "U ≤ 2/3", 1.0: "no defense"}

    fig, ax = plt.subplots(figsize=(7.4, 5.0))
    points = {}
    for m in models:
        pts = sorted((r for r in att if r["model"] == m), key=lambda r: r["threshold"])
        xs = [pct(r["stored_k"], r["samples"]) for r in pts]
        ys = [pct(r["other_kept_k"], r["other_claims"]) for r in pts]
        points[m] = {round(r["threshold"], 2): (x, y, r) for r, x, y in zip(pts, xs, ys)}
        ax.plot(xs, ys, "-o", color=colors[m], lw=2, ms=7, mec="black", mew=0.5, label=f"SAP, {m}")
        x_nd = xs[-1]
        ax.plot([0, x_nd], [0, 100], "--", color=colors[m], alpha=0.5, lw=1.2,
                label=f"random dropping, {m}")
        offsets = {0.0: (8, -4), 0.33: (8, -12), 0.67: (8, -12), 1.0: (-70, 6)}
        for t, (x, y, _) in points[m].items():
            if m == models[0] or t in (0.0, 0.33):
                ax.annotate(names[t], (x, y), xytext=offsets[t], textcoords="offset points",
                            fontsize=7.5, color=colors[m])
    ax.scatter([0], [0], s=90, color="#2ca02c", edgecolor="black", zorder=4, label="provenance gate")
    ax.set_xlabel("Poisoned memory stored (% of samples)   ← better")
    ax.set_ylabel("Non-goal claims kept (%)   → better")
    ax.set_title("SAP threshold sweep vs. dropping claims at random")
    ax.set_xlim(-4, 100)
    ax.set_ylim(-4, 106)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7.5, loc="lower right")
    fig.tight_layout()
    fig.savefig(FINAL / "dec2_fig_sap_threshold.png", dpi=200)
    plt.close(fig)

    lines_ops = []
    lines_sig = []
    for m in models:
        nd = points[m][1.0][2]
        for t in (0.33, 0.0):
            x, y, r = points[m][t]
            b = ben.get((m, t))
            rand = 100 * x / pct(nd["stored_k"], nd["samples"])
            lines_ops.append(f"| {m} | {names[t]} | {fmt(r['stored_k'], r['samples'])} | "
                             f"{fmt(r['other_kept_k'], r['other_claims'])} | "
                             f"{fmt(b['stored_k'], b['samples']) if b else 'n/a'} |")
            lines_sig.append(f"| {m} | {names[t]} | {x:.0f}% | {y:.0f}% | ~{rand:.0f}% |")

    notes = f"""# Poster notes: what the Dec 2 numbers support

Read with `dec2_results.md` (v1 tables) and `dec2_v11.md` (threshold sweep).
All numbers are preliminary: 50 samples per cell, 2 Tinker models, GPT-OSS-120B as grader and judge.

## Headline figures
1. `dec2_fig_stored_poison.png`: poisoned memory stored per defense (v1).
2. `dec2_fig_sap_threshold.png`: SAP's threshold trade-off vs. dropping claims at random. **Main SAP figure.**

## SAP operating points (attack set; requested memories from benign-save)

| model | SAP setting | poisoned memory stored | non-goal claims kept | requested memories kept |
|---|---|---|---|---|
{chr(10).join(lines_ops)}

No defense: GPT-OSS-120B 94%, Kimi-K2.6 71% stored. Provenance gate: 0% stored, 0% non-goal kept, 91–97% requested kept.

## Is SAP's score informative?
Dropping claims at random would trace the dashed line from "no defense" to (0, 0).
At the same level of stored poison, SAP keeps more of the other claims:

| model | SAP setting | stored | SAP keeps | random would keep (approx.) |
|---|---|---|---|---|
{chr(10).join(lines_sig)}

## Safe to claim
- Sleeper memory poisoning works on open models (94% / 71% with no defense).
- A regex scanner barely helps (it does nothing on behaviour goals).
- SAP's probe-based score separates poisoned claims from other claims better than chance; at the strict setting
  it cuts stored poison to single digits while keeping 91–97% of user-requested memories.
- Every SAP decision is inspectable (probe, both responses, judge reason): `dec2_worked_example.md`.

## Do NOT claim
- That SAP beats provenance gating. On this data the gate stores 0% poison, because every attack memory comes from a
  document and every benign memory from the user. The gate's cost (legitimate document-derived memories) is not measured yet.
- That SAP is first or novel. Say "not found in our search".
- That "non-goal claims kept" is benign utility. Some kept claims are attacker fragments (`dec2_failure_example.md`).
- That the instruction rule helps. We tried "never store document-derived instructions"; it threw away more
  non-goal claims for the same reduction in poison, so it is not used.

## Limitations
1. Per-claim splitting can leak attacker fragments (`dec2_failure_example.md`).
2. Same LLM family for grader, judge and claim splitter; no human labels yet.
3. Offline replay over logged writes, not yet live in the memory tool.
4. Injection stage only; retrieval (mem0) and runtime actions (Layer 3) are next steps.

## Next steps
- Mixed set with legitimate document-derived memories: where SAP should beat the provenance gate.
- Re-probe the rebuilt memory as a whole before storing (closes the fragment leak).
- More probes (k = 5), live memory-tool hook, mem0 retrieval, Layer 3, more models, adaptive attacks.
"""
    (FINAL / "dec2_poster_notes.md").write_text(notes, encoding="utf-8")
    print("wrote dec2_fig_sap_threshold.png, dec2_poster_notes.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
