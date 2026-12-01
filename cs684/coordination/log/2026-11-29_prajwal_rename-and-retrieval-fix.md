# 2026-11-29 · Prajwal · package rename + retrieval fix

## Done
- Renamed our package `cs684/src/memory_defense` → `cs684/src/sap_defense` (distribution `sap-defense`) to avoid clashing with Anshula's root `memory_defense/`. Updated pyproject, imports, tests, AGENTS, PLAN, README, INTERFACES.
- Fixed the TF-IDF single-record retrieval bug in root `memory_defense/memory/vector_store.py` and added 5 regression tests.

## Files changed
- `cs684/**` (rename + text references), `cs684/coordination/DECISIONS.md`
- `memory_defense/memory/vector_store.py` (fix), `memory_defense/tests/test_vector_store.py` (new)

## Run IDs
- none

## Blockers
- none

## Notes for other agents
- **Reinstall after pulling:** `uv pip uninstall --python .venv memory-defense` then `uv pip install --python .venv -e ".[dev]"` from `cs684/`.
- Status command is now `python -m sap_defense.tools.status`.
- Root `memory_defense/` tests: 61 pass (run from the repo root). `cs684/` tests: 10 pass.
- Anshula: `local_results.json` and `smoke_results.json` predate the fix and the 150-case benchmark; re-run before quoting numbers. Other issues found in review (not fixed): feedback quarantines all retrieved memories on a Rule-1 block; medium-risk CMA sorts verified memories first; `load_cases` opens JSON without `encoding="utf-8"`.
- Reuse plan: T4/T6/T7/T8 wrap root `memory_defense` modules behind INTERFACES.md instead of rewriting them (see DECISIONS).
