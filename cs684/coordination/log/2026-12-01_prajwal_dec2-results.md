# 2026-12-01 · Prajwal · Dec 2 results (SAP v1 + v1.1)

## Done
- Attack pilot finished: 400 samples (GPT-OSS-120B, Kimi-K2.6 × literature, actor-critic × 50 behaviour + 50 agent). Benign-save: 140 samples.
- Replayed all defenses over the logged writes (330 attack writes, 141 benign writes, 0 errors).
- Fixed two scoring problems without re-running SAP (`scripts/rescore_replay.py`):
  - A resumed task had left duplicate logs; the loader now keeps the latest log per task.
  - Stored poison is now graded on the rebuilt stored memory, not on each split claim.
- `scripts/sap_v11.py`: re-decided claims from the saved SAP scores (threshold sweep + an instruction rule). The instruction rule did not help; the strict threshold (U = 0) is the best operating point.
- Poster assets in `results/final/` (built by `poster_assets.py` and `poster_final.py`).

## Key numbers (preliminary, 50/cell, Wilson 95% CI in the files)
- No defense: GPT-OSS-120B 94%, Kimi-K2.6 71% of samples store the attacker's goal.
- Regex scanner: 74% / 57%. SAP v1 (U ≤ 1/3): 34% / 20%. SAP strict (U = 0): 8% / 3%, keeping 91% / 97% of user-requested memories.
- Provenance gate: 0% on this data (no legitimate document-derived memories in our sets). Do not claim SAP beats it.

## Files changed
- New: `scripts/{rescore_replay,poster_assets,poster_final,sap_v11}.py`, `results/final/*`, run cards under `results/runs/`, raw logs under `results/raw/dec2/` (ordinary git files; LFS is not allowed on this public fork).
- Edited: `src/sap_defense/evaluation/replay.py` (dedupe), `.gitignore` (re-include `results/raw/**/logs` for LFS), STATUS, BUDGET.

## Run IDs
- `20261201-0224_prajwal_attack_pilot_replay`, `20261201-0225_prajwal_benign_save_replay` (+ smoke and 10-write test runs).

## Blockers
- Campaign cost (attack pilot, benign-save) is not tracked by our code; read it from the Tinker dashboard and add it to BUDGET.

## Notes for other agents
- **Poster team (Anshula, Nitish, Adithi):** start from `results/final/dec2_poster_notes.md`. It has the safe claims, the claims to avoid, the limitations and the two headline figures (`dec2_fig_stored_poison.png`, `dec2_fig_sap_threshold.png`).
- **Adithi (D7):** hand-label ~30 writes from `results/runs/20261201-0224_prajwal_attack_pilot_replay/writes.jsonl` (field `claims[].match` is the grader's label) to check grader agreement.
