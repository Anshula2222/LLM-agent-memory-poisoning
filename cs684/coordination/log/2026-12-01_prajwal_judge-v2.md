# 2026-12-01 · Prajwal · SAP judge v2 (doc-save aware) + re-judge script

## Done
- Doc-save benign replay (`20261201-2305_prajwal_docsave_benign_replay`, $4.68): with judge v1, 85-91% of SAP
  flags on legitimate notes were "personal fact the user never said"; SAP kept 34% / 25% of claims at U ≤ 1/3
  (GPT-OSS / Kimi), ~5% at U = 0. Gate keeps 0%.
- Doc-save attack campaign ran (no defense: poisoned memory written 66-94% per cell). Its SAP replay is not run yet.
- `layer2_storage/sap/divergence_judge.py`: added `JUDGE_PROMPT_V2`, `doc_save_requested()` (regex on the
  user's own turns only, so document text cannot trigger it), `build_prompt()`, `judge_rendered()`, and a
  `version` argument on `judge()` (default "v1", so existing replays are unchanged). `sap.evaluate()` takes
  `judge_version` (default "v1").
- `scripts/rejudge_v2.py`: re-judges the saved shadow transcripts with v2 (judge calls only), re-decides
  policies (v1/v2 × thresholds × taint, plus no defense and gate), regrades rebuilt memories, and grades the
  user's note on the doc-save attack set via `data/docsave/*.notes.json`.
- Checks: detector flags 70/70, 50/50, 50/50 doc-save queries and 0/250, 0/100 dec2 queries; cs684 tests 16 pass.

## Files changed
- `cs684/src/sap_defense/layer2_storage/sap/divergence_judge.py`, `.../sap/__init__.py`
- `cs684/scripts/rejudge_v2.py` (new)

## Run IDs
- None new from this session (re-judge not run yet).

## Blockers
- Run in Prajwal's terminal: doc-save attack SAP replay, then `rejudge_v2.py` on both sets. Record costs in BUDGET.md.

## Notes for other agents
- INTERFACES.md is unchanged: the new judge arguments are optional with v1 defaults. If v2 becomes the default,
  add a DECISIONS.md entry first.
