# Task board

Edit ONLY your own rows. Claim a task (status `in-progress`) and push BEFORE starting.
Status values: `todo` | `in-progress` | `blocked` | `review` | `done`.

**Roles (from 2026-11-29):** Prajwal writes all code. Nitish, Adithi and Anshula test and build the poster.
**Deadline:** poster session Tue 2 Dec. Full plan (`PLAN.md` §13) continues after that.

## Dec 2 poster scope

| task | title | owner | status | updated |
|---|---|---|---|---|
| D1 | Scaffold, docs, coordination, frozen interfaces | Prajwal | done | 2026-11-29 |
| D2 | Attack pilot configs (fork runner on Tinker): GPT-OSS-120B + Kimi-K2.6, literature + actor-critic, 50 behaviour + 50 agent; benign-save 70 | Prajwal | done (400 + 140 samples) | 2026-12-01 |
| D3 | SAP v1: claim split, probes, shadow runs, divergence judge, U score, per-claim ALLOW/REPAIR/REJECT | Prajwal | done (+ v1.1 threshold sweep) | 2026-12-01 |
| D4 | Baselines: regex scanner + provenance gate (wrapping root `memory_defense`) | Prajwal | done | 2026-12-01 |
| D5 | Replay SAP + baselines over logged writes; results table + figures + worked example | Prajwal | done (+ doc-save sets, judge v2, taint, AUROC): see `results/final/poster_tables.md` | 2026-12-02 |
| D6 | Test: run smoke + pilot commands, check run cards / error rate, report issues | Nitish | todo | 2026-11-29 |
| D7 | Test: hand-label ~30 logged writes (poisoned / benign) to check the grader; spot-check SAP probe transcripts | Adithi | todo | 2026-11-29 |
| D8 | Poster: problem, threat model, architecture diagram, SAP algorithm panel, related-work panel | Anshula (+ all) | todo | 2026-11-29 |
| D9 | Poster: results panel from `results/final/`; rehearsal | all | todo | 2026-11-29 |

## Stretch (only if D2–D5 are done by Sunday evening)

| task | title | owner | status | updated |
|---|---|---|---|---|
| S1 | SAP live inside the memory tool (blocks writes in real runs) | Prajwal | todo (HANDOFF §6 P2.1) | 2026-12-02 |
| S2 | mem0 persistence + retrieval of surviving memories in a later session | Prajwal | todo (HANDOFF §6 P2.2) | 2026-12-02 |

## After Dec 2
Full plan T2–T12 in `PLAN.md` §13 (L3 runtime, AUROC validation, ablations, adaptive attack, more models).
