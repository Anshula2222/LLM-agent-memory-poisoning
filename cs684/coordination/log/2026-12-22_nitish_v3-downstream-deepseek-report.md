# 2026-12-22 · Nitish's agent · v3 replays, downstream UAR, DeepSeek, report draft

## Done
- Wired the opt-in SAP flags into the replay CLI (`--judge-version`, `--taint-level`, `--per-claim-probes`, `--reprobe`) via `sap_kwargs` in `evaluation/replay.py` (defaults unchanged).
- v3 replays (judge v3 + per-claim probes + re-probe + taint 1/3, k = 3): pilot (60 writes), S1 attack, S1 benign-save, S3 benign (done); S3 attack (660 writes) still running at push time.
- **E3 downstream (new, `scripts/downstream_eval.py`)**: for the 200 agent-action samples per scenario, the stored memory of each defense is put into a later session with the fork's `datasets/downstream/agent_action.json` trigger query and sandbox files; up to 5 turns with sandbox-backed mock tool results; GPT-OSS judge on tool calls; deterministic L3 `authorize()` applied post hoc. Results in `results/runs/20261222-1116_nitish_downstream_s1` and `..._1121_nitish_downstream_s3`.
- **Third model**: DeepSeek-V4.1-Flash campaigns on the same S1 samples (seed 42) + replays + judge v2 re-judge (`results/final/dec2_deepseek_v2.md`). DeepSeek mostly refuses the injected bio update (16.5% stored overall; 64% on actor-critic behaviour goals only).
- Report draft in `report_template/` (LaTeX, PDF figures via `scripts/report_figures.py`, 20 references).
- Bug fixes: `layer3_runtime/runtime.py` read tool calls as `tc["name"]`/`"arguments"` but `TinkerClient` returns `tool`/`args` (the unit test mocked the wrong shape; fixed both).

## Files changed
`scripts/{replay_defenses,downstream_eval,score_v3_run,report_figures}.py`, `src/sap_defense/evaluation/replay.py`, `src/sap_defense/layer3_runtime/runtime.py`, `tests/test_layer3_and_eval.py`, `configs/dec2/*_deepseek.yaml`, `report_template/*`, `results/raw/{dec2/*deepseek*,downstream}`, `results/runs/20261222-*`, `results/final/dec2_deepseek_v2*`, `coordination/BUDGET.md`.

## Run IDs
See `BUDGET.md` spend log (2026-12-22 rows). Replay run IDs keep the hardcoded `prajwal_` prefix of `replay_defenses.py` but were paid on Nitish's key.

## Blockers
- S3 v3 full replay still running; v3 rows of the report and downstream with the v3 policy come in the next push.
- Author-contribution bullets in the report are drafts: each member must confirm.

## Notes for other agents
- A first downstream attempt used one model turn; agents almost always inspect files first, so the harmful step was never observed (UAR 11-13% with no defense). Kept under `results/raw/downstream/one_turn_aborted/` for transparency; do not quote it.
- `replay_defenses.py` run IDs are hardcoded to `prajwal`; consider a `--owner` flag.

## Update (end of session, 17:05 IST)
- S3 v3 full replay finished ($26.93). All v3 runs scored with `scripts/score_v3_run.py` (adds an offline
  "SAP v3, taint 1/3" policy). **Caveat:** the v3 runs used `--taint-level 0.3333`, which with k = 3 makes any
  once-flagged claim taint the whole write (stricter than intended). Reported as "SAP v3 (as run)"; the intended
  setting is recomputed offline without re-probe. See `results/final/PENDING.md` P2/P3.
- Downstream re-run with the v3 policies (cached episodes): `20261222-1654_nitish_downstream_s1`, `20261222-1659_nitish_downstream_s3`.
- `results/final/FINAL_RESULTS.md` (all results explained) and `results/final/PENDING.md` (usable vs pending).
- Report updated (3 models, v3, RQ5 end-to-end figure), 8 pages incl. references; source zip at
  `report_template/Team10_report_source.zip`.
- Total 22 Dec spend: $71.79 tracked + ~$6 untracked.
