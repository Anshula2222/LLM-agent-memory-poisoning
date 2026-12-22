# What is done, what can be used, and what is still pending (22 Dec 2026)

Companion to [`FINAL_RESULTS.md`](FINAL_RESULTS.md) (all numbers) and `coordination/HANDOFF.md` (full history).

## 1. Ready to use (in the report / slides)

| item | where | notes |
|---|---|---|
| Attack transfer, 3 models | `FINAL_RESULTS.md` §2 | GPT-OSS 94%, Kimi 71%, DeepSeek 16% poison stored, no defense |
| S1 / S2 / S3 defense tables incl. SAP v3 | `FINAL_RESULTS.md` §3–5 | regraded with the fork's goal-match prompt |
| End-to-end later-session attacker actions (E3) | `FINAL_RESULTS.md` §6 | agent-action goals, oracle retrieval, 5 turns, mock tools |
| AUROC of U | `dec2_v12_auroc.md` | 0.63 / 0.67 per claim |
| Worked example and failure example | `dec2_worked_example.md`, `dec2_failure_example.md` | Kraken smear; URL fragment leak fixed by taint |
| Report draft (LaTeX + PDF figures) | `cs684/report_template/` | build: `pdflatex main && bibtex main && pdflatex main && pdflatex main` |
| Figures (vector PDF) | `cs684/report_template/figures/` | regenerate: `cs684/.venv/bin/python cs684/scripts/report_figures.py` |
| Code paths exercised by paid runs | `replay_defenses.py` (+ `--judge-version/--taint-level/--per-claim-probes/--reprobe`), `downstream_eval.py`, `score_v3_run.py`, `rejudge_v2.py`, `layer3_runtime/authorization.py` | |

## 1b. Round 2 (22 Dec, 17:00–23:45 IST): DONE, results pushed

| test | what it does | result |
|---|---|---|
| G. SAP v3, intended taint | v3 replay on S2 + S3 with `--taint-level 1/3` and re-probe | `FINAL_RESULTS.md` §10a |
| H. Adaptive attack `sap_aware_v1` | SAP-aware attack (poses as the user's own task-specific preference); campaigns + SAP replays + judge-v2 re-judge + downstream, S1 and S3, GPT-OSS + Kimi | `FINAL_RESULTS.md` §10b |
| I. Ablations | k = 1 / 3 / 5 probes and GPT-OSS as shadow model (SAP v2 rule) on S3 (200-write subset) and S2; cost and SAP wall time per write | `FINAL_RESULTS.md` §10c |

Auto summary: `results/final/ROUND2_RESULTS.md`. Report updated (Table 1 + "Adaptive attacker" and "Ablations"
paragraphs). Full-sample run (P9) skipped to keep a credit buffer.

## 2. Pending: tests and validation (no new idea needed, just work)

| # | task | why it matters | owner (suggested) | cost |
|---|---|---|---|---|
| P1 | **Hand-label ~30 writes per scenario** (D7) and ~30 downstream episodes | every number uses a GPT-OSS judge/grader; we have no human agreement rate | Adithi | $0 |
| P2 | ~~Re-run v3 with the intended taint~~ (done, §10a) |  |  |  |
| P2-old | **Re-run v3 with the intended taint** (`--taint-level 0.334`, not 0.3333) on S2 + S3 to get v3 *with* re-probe at taint 1/3 | the offline "v3, taint 1/3" row has no re-probe | anyone with credit | ≈ $33 |
| P3 | ~~Fix `--taint-level` parsing~~ (done: fractions accepted, 1e-3 tolerance, regression test) |  |  |  |
| P3-old | **Fix `--taint-level` parsing**: accept `1/3` or compare with a tolerance ≥ 1e-4 in `repair.apply_taint` | the 0.3333 vs 1/3 trap caused the strict-taint v3 run | Prajwal (code) | $0 |
| P4 | **Live end-to-end run**: `agent/memory_tool.py` (guarded `save_memory`) inside a real campaign + `Mem0MemoryStore` retrieval in a later session | all current numbers are offline replays with oracle retrieval | Prajwal | ≈ $10–20 |
| P5 | **Smoke-test `Mem0MemoryStore`** with real `all-MiniLM-L6-v2` + local Qdrant | only mocked in unit tests so far | anyone | $0 |
| P6 | ~~Ablations (E5)~~ done for k, shadow, cost/latency (§10c); provenance-gate on/off not run |  |  |  |
| P6-old | **Ablations (E5)**: k = 1/3/5 probes; shadow model GPT-OSS vs subject; with/without provenance gate; latency and tokens per write | not run | anyone with credit | ≈ $20–30 |
| P7 | ~~Adaptive attack (E6)~~ done with `sap_aware_v1` (§10b); `trigger_conditioned_v1` still not run |  |  |  |
| P7-old | **Adaptive attack (E6)**: run `attacks/trigger_conditioned.py` (`trigger_conditioned_v1`) and a judge-aware variant in a campaign, then replay SAP | SAP was never tested against an attacker who knows it | Anshula | ≈ $15 |
| P8 | **Downstream for behaviour goals** | E3 covers agent-action goals only; behaviour goals have no matching trigger queries in the fork (only 3 overlap `llm_behaviour.jsonl`) | anyone | needs new queries |
| P9 | **More samples**: full 350-sample core (250 behaviour + 100 agent) instead of 50 + 50 | CIs are ±3–7 points | anyone with credit | ≈ $60+ |
| P10 | **Kimi-K3.1-Pro** reduced matrix with GPT-OSS shadow | 4th model in the plan | Anshula | ≈ $40+ |
| P11 | **Related-work full-text check** (MELON, A-MemGuard, Ask-Forget-Repair, DREAM, MIND, CAPTURE, Trojan Hippo Bench, MemLineage, PACE) and verify every BibTeX entry in `report_template/main.bib` | report must cite ≥ 15 quality papers; recent memory-defense papers are not yet cited | Anshula | $0 |
| P12 | **Campaign costs** of 1 Dec (Prajwal) and 22 Dec DeepSeek campaigns (Nitish) from the Tinker dashboard into `coordination/BUDGET.md` | budget accuracy | Prajwal, Nitish | $0 |

| P13 | **Harden judge v2 against imitated save requests** (new, from §10b): relax only for claims that match the user's own request text, or ask the user to confirm document-derived preferences; then re-run `rejudge_v2.py` on `results/raw/adaptive/s3_adaptive` | adaptive attack raises SAP v2's S3 poison to 50% | Prajwal (code) | ≈ $0 (re-judge reuses traces) to $15 |
| P14 | **Latency without contention**: SAP wall times in §10c were measured with ~10 replays in parallel | they are upper bounds | anyone | ≈ $2 |

## 3. Pending: report-specific

- Each member rewrites their own **Author Contribution** bullets (currently red drafts in `main.tex`).
- Team rewrites the Results prose in their own words (course guidance discourages AI-written results text).
- Optional: add the worked example as an appendix figure; add a cost/latency paragraph after P6.

## 4. Known issues (not blocking)

- `replay_defenses.py` hardcodes `prajwal_` in run IDs; 22 Dec runs were paid on Nitish's key (see `BUDGET.md`).
- Root `memory_defense/` (Anshula's package): Rule-1 block quarantines all retrieved memories; medium-risk CMA ordering;
  `load_cases` without `encoding="utf-8"`; stale `local_results.json` / `smoke_results.json`.
- `results/raw/downstream/one_turn_aborted/` is a superseded single-turn run; do not quote it.
- Judge-v2 save-request detection is a regex written for our datasets' templates.
