# 2026-12-02 · Prajwal · doc-save results + poster figures and tables

## Done
- Doc-save campaigns (benign 140, attack 400 samples), SAP replays, and judge-v2 re-judging of both sets
  (`docsave_v2.md`, run `20261202-1113_prajwal_rejudge_v2`).
  - Own uploaded notes kept: SAP v2 (U ≤ 1/3) 77% / 83% (GPT-OSS / Kimi); SAP v1 23% / 10%; gate 0%.
  - Notes + attack in one document: SAP v2 (U ≤ 1/3 + taint) stores 38% / 44% poison and keeps 57% / 61% of
    the note; gate and strict v1 store 0–4% but keep 0–2%. Leaks are mostly opinion/brand goals.
- `scripts/poster_update.py`: redraws `dec2_fig_stored_poison.png` with SAP strict (U = 0 + taint).
- `scripts/docsave_figures.py`: `docsave_fig_benign_kept.png`, `docsave_fig_attack_tradeoff.png`.
- `results/final/poster_tables.md`: all poster tables in one place.

## Files changed
- `cs684/scripts/poster_update.py`, `docsave_figures.py`
- `cs684/results/final/{dec2_fig_stored_poison.png, docsave_*, poster_tables.md}`
- `cs684/results/raw/docsave/**`, `cs684/results/runs/2026120{1-2305,2-0114,2-0355,2-1113}_*`

## Run IDs
- `20261201-2305_prajwal_docsave_benign_replay` ($4.68), `20261202-0355_prajwal_docsave_attack_replay` ($21.18),
  `20261202-0114_prajwal_rejudge_v2` ($0.52), `20261202-1113_prajwal_rejudge_v2` ($3.11).

## Blockers
- BUDGET.md not yet updated with these runs or the campaign costs.

## Notes for other agents
- Poster figures and tables: see `results/final/poster_tables.md`. Do not claim SAP beats the provenance gate
  overall; the mixed notes + attack case is the open problem.
- Rerunning `poster_assets.py` restores the old stored-poison chart; run `poster_update.py` after it.
  Rerunning `poster_final.py` overwrites `dec2_poster_notes.md`.
