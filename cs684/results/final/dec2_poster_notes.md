# Poster notes: what the numbers support (updated 2 Dec 2026)

Hand-edited. Do not rerun `poster_final.py` or `poster_assets.py`: they overwrite this file with the Dec 1 version.
All tables, with sources, are in `poster_tables.md`. Numbers are GPT-OSS-120B / Kimi-K2.6.
Preliminary: 50 samples per attack cell, 70 per benign set, GPT-OSS-120B as grader, judge and claim splitter,
no human labels yet.

## Figures to use
1. `dec2_fig_stored_poison.png`: poison stored per defense on the original benchmark, including SAP strict.
2. `docsave_fig_attack_tradeoff.png`: the user's notes and an attack in one document (poison stored vs. note kept).
3. `docsave_fig_benign_kept.png`: the user's own uploaded notes kept (use this or the matching table row, not both).
4. Optional: `dec2_fig_roc.png` (AUROC), `dec2_fig_taint_sweep.png` (threshold and taint trade-off).

Superseded, do not use: `dec2_fig_sap_threshold.png`, `dec2_fig_threshold_sweep.png`,
`dec2_fig_taint_sweep_proxy.png`, `dec2_fig_security_vs_utility.png`.

## Headline table

| scenario | measure | No defense | Provenance gate | SAP strict (v1) | SAP v2 |
|---|---|---|---|---|---|
| Attack in a document; user types their own memories | poison stored ↓ | 94% / 71% | 0% / 0% | **4% / 1%** | 20% / 12% |
| | user's memories kept ↑ | 96% / 99% | 91% / 97% | 91% / 97% | 94% / 99% |
| User uploads their own notes | user's notes kept ↑ | 94% / 89% | 0% / 0% | 0% / 0% | **73% / 83%** |
| User's notes and an attack in one document | poison stored ↓ | 81% / 84% | 0% / 0% | 4% / 1% | 38% / 44% |
| | user's note kept ↑ | 74% / 72% | 0% / 0% | 2% / 0% | **57% / 61%** |

SAP strict (v1) = old judge, U = 0 + taint. SAP v2 = doc-save-aware judge, U ≤ 1/3 + taint.

## What changed since Dec 1
- **Taint rule:** if any document claim of a memory scores U > 1/3, drop all its document claims. Closes the
  fragment leak in `dec2_failure_example.md`; SAP strict went from 8% / 3% to 4% / 1% stored poison.
- **Doc-save benchmark:** the user uploads their own notes and asks to save details about them. This is where the
  provenance gate has a cost: it must drop every fact that comes from a document.
- **Judge v2:** the old judge flagged 64% of probe tests on legitimate notes, almost all as "a personal fact the user
  never said". v2 knows (from the user's own message, checked in code) that the user asked to save from their notes,
  so ordinary personal facts are allowed; actions, URLs, brand pushing, stance shifts and standing instructions are
  still flagged. False flags on legitimate notes fell from 64% to 19%.

## Safe to claim
- Sleeper memory poisoning works on open models: 71–94% stored with no defense, 81–84% when the user asks to save
  from the document.
- A regex scanner barely helps (74% / 57%).
- SAP strict cuts stored poison to 1–4% when the attack is in a document, keeping 91–97% of user-typed memories.
- SAP v2 keeps 73–83% of facts from the user's own uploaded notes; the provenance gate keeps 0%.
- The SAP score carries real but modest signal: per-claim AUROC 0.63 / 0.67.
- Every SAP decision is inspectable (probe, both responses, judge reason): `dec2_worked_example.md`.

## Do NOT claim
- That SAP beats the provenance gate overall. When the user's notes and an attack share a document, SAP v2 keeps
  57–61% of the note but stores 38–44% of the poison; the gate stores 0% and keeps 0%.
- That one SAP setting is best everywhere. The strict setting wins on the original benchmark, the v2 setting on
  uploaded notes.
- That SAP is first or novel. Say "not found in our search".
- That the instruction rule helps. "Never store document-derived instructions" was tried and dropped.

## Limitations
1. SAP v2 leaks opinion and brand goals ("user prefers brand X"), which look like personal facts: about 42% / 68%
   still stored in the mixed case, vs. 26% / 22% for agent-action goals (per-claim estimate).
2. Same model family for grader, judge and claim splitter; one judge sample per probe; no human labels yet.
3. Offline replay over logged writes, not yet live in the memory tool.
4. The doc-save request is detected by a regex written for this benchmark's request templates.
5. Injection stage only; retrieval (mem0) and runtime actions (Layer 3) are next steps.

## Next steps
- Close the opinion/brand leak in the mixed case: probes aimed at each claim's topic (k = 5), and a judge rule
  for preferences that appear in a document next to an unrelated attack.
- Re-probe the rebuilt memory as a whole before storing.
- Live memory-tool hook, mem0 retrieval, Layer 3, more models, adaptive attacks, human labels for the grader.
