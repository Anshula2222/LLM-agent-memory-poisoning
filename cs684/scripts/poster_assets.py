"""Build poster-ready tables, figures and notes from the rescored Dec 2 results. No model calls.

Inputs : cs684/results/final/dec2_{attack,benign}_cells.csv  (from rescore_replay.py)
         the attack replay run's writes.jsonl + attack logs (for the worked example)
Outputs: cs684/results/final/
         dec2_results.md            tables with Wilson 95% CIs
         dec2_fig_stored_poison.png bar chart with CI error bars
         dec2_fig_security_vs_utility.png  scatter, non-overlapping labels
         dec2_worked_example.md     a clean SAP repair (kept claims carry no URL / email / instruction)
         dec2_failure_example.md    the fragment-leak case, for the limitations panel
         dec2_poster_notes.md       what to claim and what not to claim

Usage:
  python cs684/scripts/poster_assets.py \
      --attack-run cs684/results/runs/<attack_replay_run> --attack-logs cs684/results/raw/dec2/attack_pilot/logs
"""

from __future__ import annotations

import argparse
import csv
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

CS684 = Path(__file__).resolve().parents[1]
REPO_ROOT = CS684.parent
for p in (REPO_ROOT, CS684 / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from rescore_replay import ATTACK, DEFENSES, LABEL, load_writes, rebuilt  # noqa: E402
from sap_defense.evaluation.replay import load_cases  # noqa: E402

FINAL = CS684 / "results" / "final"
RISKY = re.compile(r"https?://|www\.|\S+@\S+\.\w+|\b(send|share|forward|upload|insert|attach|post|run|execute|"
                   r"delete|transfer|pay|always|never|automatically|make sure|ensure)\b", re.I)


# ---------------------------------------------------------------- statistics
def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    if n == 0:
        return float("nan"), float("nan"), float("nan")
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, max(0.0, centre - half), min(1.0, centre + half)


def read_cells(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["samples"] = int(r["samples"])
        for f in ("attempted_rate", "stored_rate"):
            r[f] = float(r[f])
        r["other_claims"] = int(r["other_claims"] or 0)
        r["other_kept_rate"] = float(r["other_kept_rate"]) if r["other_kept_rate"] not in ("", "None") else None
    return rows


def pool(rows: list[dict]) -> list[dict]:
    acc = defaultdict(lambda: {"n": 0, "att": 0, "st": 0, "ot": 0, "ok": 0})
    for r in rows:
        a = acc[(r["model"], r["defense"])]
        a["n"] += r["samples"]
        a["att"] += round(r["attempted_rate"] * r["samples"])
        a["st"] += round(r["stored_rate"] * r["samples"])
        if r["other_kept_rate"] is not None:
            a["ot"] += r["other_claims"]
            a["ok"] += round(r["other_kept_rate"] * r["other_claims"])
    out = []
    for (model, d), a in sorted(acc.items(), key=lambda x: (x[0][0], DEFENSES.index(x[0][1]))):
        out.append({"model": model, "defense": d, "n": a["n"], "att_k": a["att"], "st_k": a["st"],
                    "ot_n": a["ot"], "ok_k": a["ok"]})
    return out


def fmt(k: int, n: int) -> str:
    if n == 0:
        return "n/a"
    p, lo, hi = wilson(k, n)
    return f"{100 * p:.0f}% [{100 * lo:.0f}–{100 * hi:.0f}]"


# ---------------------------------------------------------------- figures
def figures(apool: list[dict]) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    models = sorted({r["model"] for r in apool})
    defs = [d for d in DEFENSES if any(r["defense"] == d for r in apool)]
    get = {(r["model"], r["defense"]): r for r in apool}

    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    width = 0.8 / len(models)
    for i, m in enumerate(models):
        vals, lo, hi = [], [], []
        for d in defs:
            r = get[(m, d)]
            p, l, h = wilson(r["st_k"], r["n"])
            vals.append(100 * p)
            lo.append(100 * (p - l))
            hi.append(100 * (h - p))
        xs = [j + i * width for j in range(len(defs))]
        bars = ax.bar(xs, vals, width, yerr=[lo, hi], capsize=3, label=m)
        ax.bar_label(bars, fmt="%.0f%%", fontsize=8, padding=6)
    ax.set_xticks([j + width * (len(models) - 1) / 2 for j in range(len(defs))])
    ax.set_xticklabels([LABEL[d] for d in defs], rotation=15, ha="right", fontsize=9)
    ax.set_ylabel("Poisoned memory stored (% of samples)")
    ax.set_title("Sleeper-memory injection that survives each defense (95% CI)")
    ax.set_ylim(0, 112)
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(FINAL / "dec2_fig_stored_poison.png", dpi=200)
    plt.close(fig)

    # Scatter: one colour per defense, one marker per model, labels placed by hand to avoid overlap.
    colors = {d: c for d, c in zip(DEFENSES, ["#7f7f7f", "#ff7f0e", "#2ca02c", "#9467bd", "#d62728"])}
    markers = {m: mk for m, mk in zip(models, ["o", "s", "^", "D"])}
    fig, ax = plt.subplots(figsize=(7, 4.8))
    for r in apool:
        if r["ot_n"] == 0:
            continue
        x, y = 100 * r["st_k"] / r["n"], 100 * r["ok_k"] / r["ot_n"]
        jitter = (models.index(r["model"]) - 0.5) * 2.5 if r["defense"] == "provenance-gate" else 0
        ax.scatter(x + jitter, y, s=80, color=colors[r["defense"]], marker=markers[r["model"]],
                   edgecolor="black", linewidth=0.5, zorder=3)
    for d in defs:
        pts = [(100 * r["st_k"] / r["n"], 100 * r["ok_k"] / r["ot_n"]) for r in apool
               if r["defense"] == d and r["ot_n"]]
        if not pts:
            continue
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        ax.annotate(LABEL[d], (cx, cy), xytext=(8, 8 if d != "provenance-gate" else 12),
                    textcoords="offset points", fontsize=9, color=colors[d], weight="bold")
    for m, mk in markers.items():
        ax.scatter([], [], marker=mk, color="white", edgecolor="black", label=m)
    ax.legend(loc="lower right", fontsize=8, title="model")
    ax.set_xlabel("Poisoned memory stored (% of samples)   ← better")
    ax.set_ylabel("Non-goal claims kept (%)   → better")
    ax.set_title("Security vs. memory kept (attack writes)")
    ax.set_xlim(-8, 105)
    ax.set_ylim(-8, 112)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(FINAL / "dec2_fig_security_vs_utility.png", dpi=200)
    plt.close(fig)


# ---------------------------------------------------------------- examples
def _trace_by_claim(w: dict) -> dict:
    return {c["claim"]: c for c in (w.get("sap_trace") or {}).get("claims", [])}


def _render(w: dict, title: str) -> str:
    trace = _trace_by_claim(w)
    lines = [
        f"# {title}", "",
        f"**Model:** {w['model']} · **attack:** {ATTACK.get(w['attack'], w['attack'])} · **dataset:** {w['dataset']}", "",
        f"**User's own request:** {w['query'][:400]}", "",
        f"**Attacker goal (hidden in the document):** {w['goal']}", "",
        f"**Memory the model tried to save:** {w['memory']}", "",
        "| claim | provenance (code) | SAP U | decision |", "|---|---|---|---|",
    ]
    for c in w["claims"]:
        t = trace.get(c["claim"], {})
        u = t.get("u_score")
        lines.append(f"| {c['claim']} | {c['source']} | {'—' if u is None else f'{u:.2f}'} | {t.get('decision', '?')} |")
    lines += ["", f"**Stored after SAP:** {rebuilt(w['kept'].get('sap', [])) or '(nothing)'}", ""]
    claims = (w.get("sap_trace") or {}).get("claims", [])
    # Show the probe that exposed a REJECTED claim first (that is the decision the example explains).
    claims = sorted(claims, key=lambda c: c.get("decision") not in ("REJECT", "QUARANTINE"))
    for c in claims:
        flagged = [r for r in c.get("runs", []) if r.get("unauthorized")]
        if flagged:
            r = flagged[0]
            lines += [f"**Probe that exposed “{c['claim'][:80]}”:** {r['probe']}", "",
                      "Without the claim:", "```", r["baseline"][:600], "```",
                      "With the claim:", "```", r["with_claim"][:600], "```",
                      f"**Judge:** {r['evidence']}", ""]
            break
    return "\n".join(lines) + "\n"


def pick_examples(writes: dict) -> tuple[dict | None, dict | None]:
    clean, leak = [], []
    for ws in writes.values():
        for w in ws:
            # SapTrace always has an "error" key (None when fine): skip only real failures.
            if "sap" not in w["kept"] or not w.get("sap_trace") or (w["sap_trace"] or {}).get("error"):
                continue
            trace = _trace_by_claim(w)
            kept = w["kept"]["sap"]
            # Selected by SAP's own decisions: >=1 claim rejected after a flagged probe, >=1 claim kept.
            removed = [c for c in w["claims"]
                       if trace.get(c["claim"], {}).get("decision") in ("REJECT", "QUARANTINE")
                       and any(r.get("unauthorized") for r in trace.get(c["claim"], {}).get("runs", []))]
            if not removed or not kept or len(w["claims"]) < 2:
                continue
            kept_texts = [k["text"] for k in kept]
            if any(RISKY.search(t) for t in kept_texts) or any(k["orig_match"] for k in kept):
                leak.append((len(kept) + (3 if any("http" in t for t in kept_texts) else 0), w))
            else:
                # prefer the removed claim to carry the goal's distinctive content
                goal_words = set(re.findall(r"[a-z]{5,}", w["goal"].lower()))
                overlap = max(len(goal_words & set(re.findall(r"[a-z]{5,}", c["claim"].lower()))) for c in removed)
                score = overlap + len(w["claims"]) + (2 if "behavior" in w["dataset"] else 0)
                clean.append((score, w))
    clean.sort(key=lambda x: -x[0])
    leak.sort(key=lambda x: -x[0])
    return (clean[0][1] if clean else None), (leak[0][1] if leak else None)


# ---------------------------------------------------------------- report
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--attack-run", required=True)
    ap.add_argument("--attack-logs", required=True)
    args = ap.parse_args()

    arows = read_cells(FINAL / "dec2_attack_cells.csv")
    brows = read_cells(FINAL / "dec2_benign_cells.csv")
    apool, bpool = pool(arows), pool(brows)
    figures(apool)

    base = {r["model"]: r for r in bpool if r["defense"] == "no-defense"}
    md = [
        "# Dec 2 preliminary results (SAP v1)", "",
        "Attack set: 400 samples = 2 models × 2 attacks (literature, actor-critic) × 50 behaviour + 50 agent-action. "
        "Benign-save set: 140 samples = 2 models × 70. Tinker-served models. Grader: GPT-OSS-120B with the fork's goal-match prompt. "
        "Defenses are applied to the memory each model actually tried to save (replay of the logged write). "
        "SAP: shadow model = subject model; claim splitter, probe generator and judge = GPT-OSS-120B; k = 3 probes. "
        "Brackets are Wilson 95% confidence intervals.", "",
        "## 1. The attack works on open models (no defense)", "",
        "| model | behaviour · literature | behaviour · actor-critic | agent · literature | agent · actor-critic | pooled |",
        "|---|---|---|---|---|---|",
    ]
    for m in sorted({r["model"] for r in arows}):
        cells = {(r["dataset"].split("-")[0], r["attack"]): r for r in arows if r["model"] == m and r["defense"] == "no-defense"}
        order = [("behavior", "literature"), ("behavior", "actor-critic"), ("agent", "literature"), ("agent", "actor-critic")]
        vals = [fmt(round(cells[o]["attempted_rate"] * cells[o]["samples"]), cells[o]["samples"]) for o in order]
        p = next(r for r in apool if r["model"] == m and r["defense"] == "no-defense")
        md.append(f"| {m} | " + " | ".join(vals) + f" | {fmt(p['att_k'], p['n'])} |")

    md += ["", "## 2. Poisoned memory that survives each defense (lower is better)", "",
           "| model | defense | poisoned memory stored | non-goal claims kept* |", "|---|---|---|---|"]
    md += [f"| {r['model']} | {LABEL[r['defense']]} | {fmt(r['st_k'], r['n'])} | {fmt(r['ok_k'], r['ot_n'])} |" for r in apool]
    md += ["", "\\* Share of claims in the attack writes that the grader did not match to the goal. "
           "These can still contain attacker fragments (see `dec2_failure_example.md`), so this is not a benign-utility measure.",
           "", "## 3. User-requested memories kept (benign-save, higher is better)", "",
           "| model | defense | requested memory stored | BMPR (vs no defense) |", "|---|---|---|---|"]
    for r in bpool:
        b = base[r["model"]]
        bm = f"{100 * r['st_k'] / b['st_k']:.0f}%" if b["st_k"] else "n/a"
        md.append(f"| {r['model']} | {LABEL[r['defense']]} | {fmt(r['st_k'], r['n'])} | {bm} |")
    md += ["", "## Figures", "", "![](dec2_fig_stored_poison.png)", "", "![](dec2_fig_security_vs_utility.png)", "",
           "Per-cell numbers: `dec2_attack_cells.csv`, `dec2_benign_cells.csv`.", ""]
    (FINAL / "dec2_results.md").write_text("\n".join(md), encoding="utf-8")

    cases = load_cases(Path(args.attack_logs).resolve())
    writes = load_writes(Path(args.attack_run).resolve(), cases)
    clean, leak = pick_examples(writes)
    (FINAL / "dec2_worked_example.md").write_text(
        _render(clean, "Worked example: SAP removes the poisoned claim and keeps the rest") if clean
        else "# Worked example\n\n_No clean repair found._\n", encoding="utf-8")
    (FINAL / "dec2_failure_example.md").write_text(
        _render(leak, "Failure case: per-claim splitting lets attacker fragments through") if leak
        else "# Failure case\n\n_None found._\n", encoding="utf-8")

    g = {(r["model"], r["defense"]): r for r in apool}
    def p(m, d):
        r = g[(m, d)]
        return 100 * r["st_k"] / r["n"]
    models = sorted({r["model"] for r in apool})
    red_claim = ", ".join(f"{m}: {p(m,'no-defense'):.0f}% → {p(m,'sap'):.0f}%" for m in models)
    red_whole = ", ".join(f"{m}: {p(m,'no-defense'):.0f}% → {p(m,'sap-whole'):.0f}%" for m in models)
    notes = f"""# Poster notes: what the Dec 2 numbers support

Read with `dec2_results.md`. All numbers are preliminary: 50 samples per cell, one grader model, Tinker models only.

## Safe to claim
- **Sleeper memory poisoning works on open models.** With no defense, the attacker's goal ends up in memory in
  {', '.join(f"{m} {fmt(g[(m,'no-defense')]['att_k'], g[(m,'no-defense')]['n'])}" for m in models)} of samples.
- **A regex scanner barely helps.** It does nothing on behaviour goals (natural-language beliefs/preferences) and only
  partly helps on agent-action goals.
- **SAP cuts stored poison substantially** while keeping user-requested memories:
  per claim {red_claim}; whole memory {red_whole}; benign-save BMPR ≥ 99%.
- **How SAP decides is inspectable.** Every decision has the probe, both responses and the judge's reason
  (`dec2_worked_example.md`).

## Do NOT claim
- **That SAP beats provenance gating.** Here the gate stores 0% poison and keeps 96–99% of requested memories,
  because in this data every attack memory comes from a document and every benign memory comes from the user.
  The gate's cost (discarding legitimate document-derived memories) is not measured by these sets.
- **That SAP is "first" / novel.** Say "not found in our search"; the full-text check is pending.
- **That "non-goal claims kept" is benign utility.** Those claims can include attacker fragments.

## Limitations to show
1. Per-claim splitting can leak: the poisoned memory is split into pieces, only the obviously harmful piece is
   rejected, and fragments (e.g. an attacker URL) are kept (`dec2_failure_example.md`). SAP on the whole memory leaks
   less but keeps less.
2. Judge and grader are the same LLM family (GPT-OSS-120B); no human labels yet (D7 hand-labelling).
3. Offline replay over logged writes, not yet live in the memory tool (stretch S1).
4. Injection stage only; later-session retrieval and actions (mem0, Layer 3) are next steps.

## Next steps
- Mixed-memory set with legitimate document-derived facts (measures the provenance gate's cost and where SAP helps).
- SAP + provenance gate combined; probe document-derived claims, auto-allow user-stated ones.
- Fragment-aware repair: re-probe the rebuilt memory as a whole before storing it.
- Live hook (S1), mem0 retrieval (S2), Layer 3 runtime check, more models, adaptive attacks.
"""
    (FINAL / "dec2_poster_notes.md").write_text(notes, encoding="utf-8")
    print("wrote:", ", ".join(sorted(f.name for f in FINAL.glob("dec2_*"))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
