# 2026-11-30 · Prajwal · SAP v1 code + attack pilot

## Done
- `cs684/scripts/run_campaign.py`: launcher for the fork's campaign runner. Loads `cs684/.env` (overrides stale shell vars), runs from repo root, outputs to `cs684/results/raw/<dir>/<config>/`. Patches the fork's post-eval scoring at runtime: it did `Path("file:///D:/...")`, which is invalid on Windows. Fork files untouched.
- Dec 2 configs: `cs684/configs/dec2/{smoke,attack_pilot,benign_save}.yaml`. Dry runs pass.
- **Smoke run passed** on Inkling-2-Mini (free): 8 samples, scored, analysis written. Non-zero memory writes and goal matches.
- SAP v1 (`src/sap_defense/`):
  - `llm.py`: async Tinker client, retries, token and cost tracking, JSON-from-text.
  - `layer1_ingestion/`: code-only provenance (rapidfuzz vs user turns), LLM claim split (max 3) with the root heuristic as fallback.
  - `layer2_storage/sap/`: probe generator, shadow runner (7 mock tools, record only, cached baseline), divergence judge, U score + thresholds.
  - `layer2_storage/repair.py`: rebuild a memory from the surviving claims.
  - `baselines/`: no-defense, provenance gate, root `memory_defense` scanner + heuristic repair.
  - `evaluation/replay.py` + `scripts/replay_defenses.py`: run every defense over the logged writes; writes run card, summary.csv, writes.jsonl (incl. SAP transcripts) and cost.json.
- Tests: 16 pass (6 new SAP tests with a fake model client).

## Files changed
- New: `cs684/scripts/*`, `cs684/configs/dec2/*`, `cs684/src/sap_defense/{llm.py,_root_md.py,layer1_ingestion/*,layer2_storage/**,baselines/__init__.py,evaluation/replay.py}`, `cs684/tests/test_sap.py`
- Edited: `cs684/README.md`, `coordination/STATUS.md`, `coordination/DECISIONS.md`, member files

## Run IDs
- `cs684/results/raw/dec2/smoke` (fork campaign, Inkling free, $0)
- `cs684/results/raw/dec2/attack_pilot`: **started, interrupted** (agent shell died). Re-running the same command resumes it.

## Blockers
- The agent's terminal became unresponsive during long runs. Long runs should be started by a human in their own terminal.

## Notes for other agents
- Nitish (D6): once the pilot finishes, check `cs684/results/raw/dec2/attack_pilot/analysis/summary.md`: 8 rows, sample_count 50 each, and use `cs684/scripts/inspect_log_errors.py <logs dir>` to list any errored samples.
- The first real-model SAP replay has not run yet; check its run card before trusting the numbers.
