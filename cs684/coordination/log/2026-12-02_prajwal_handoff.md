# 2026-12-02 · Prajwal · poster Q&A prep and handoff

## Done
- Prepared poster Q&A explanations: the SAP pipeline, architecture, taint, every poster figure, v1 vs. v2 judge,
  how the sandbox mocks tool calls, and likely judge questions. No code changes.
- Rewrote `coordination/HANDOFF.md` with the full current state (it was stale as of Dec 1) and a prioritized
  to-do list, for the next agent (the current agent's credits are expiring).
- Found two gaps between the README and the code, now recorded in HANDOFF §1 and §6:
  - probes are generated once per memory text, not per claim;
  - repair does not re-probe the rebuilt memory.
  - Also, taint exists only in the analysis scripts (`sap_v12.py::taint_keep`), not in the SAP pipeline.

## Files changed
- `cs684/coordination/HANDOFF.md` (rewritten)
- `cs684/coordination/log/2026-12-02_prajwal_handoff.md` (new)
- `cs684/coordination/members/prajwal.md`, Prajwal's rows in `cs684/coordination/STATUS.md`

## Run IDs
- None.

## Blockers
- Campaign costs (dec2 + doc-save) still need adding to `BUDGET.md` from the Tinker dashboard.
- `cs684/Team10_Poster_Final.pdf` and `cs684/results/final/poster_threat_model.md` are untracked; the PDF needs
  Prajwal's OK before committing.

## Notes for other agents
- Start from `coordination/HANDOFF.md` §6 (P0 → P3).
- Still true: do not claim SAP beats the provenance gate overall, and do not call SAP novel.
