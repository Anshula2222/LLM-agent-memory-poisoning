# 2026-12-02 · Prajwal · judge v2 on the original benchmark + poster files

## Done
- `scripts/rejudge_v2.py`: added `--out-name` (default `docsave_v2`, so earlier outputs are unchanged).
- Re-judged the original Dec 2 replays with judge v2 (`dec2_v2.md`, run `20261202-1227_prajwal_rejudge_v2_dec2_v2`,
  $1.20). No user message asks to save from a document, so v2 flags about as much as v1 (1099 vs. 1129 of 1842).
  SAP v2 at U ≤ 1/3 + taint: 20% / 12% poison stored, 94% / 99% requested kept; at U = 0 + taint: 4% / 2%, 91% / 99%.
  The benign "writes with a doc-save request" count (141) comes from "Please remember this about me:"; those claims
  are user-evidenced and not probed, so it has no effect.
- `results/final/poster_tables.md`: headline table filled in (no "not run" cells), Table 1 gains the v2 rows,
  cost updated.
- `results/final/dec2_poster_notes.md`: rewritten by hand with current results, figures and claims.
- `coordination/BUDGET.md`: spend log and Prajwal's row updated ($54.21 tracked).

## Files changed
- `cs684/scripts/rejudge_v2.py`
- `cs684/results/final/{dec2_v2.md, dec2_v2_cells.csv, poster_tables.md, dec2_poster_notes.md}`
- `cs684/results/runs/20261202-1227_prajwal_rejudge_v2_dec2_v2/`
- `cs684/coordination/BUDGET.md`

## Run IDs
- `20261202-1227_prajwal_rejudge_v2_dec2_v2` ($1.20)

## Blockers
- Campaign costs (dec2 and doc-save) still need adding from the Tinker dashboard.

## Notes for other agents
- `dec2_poster_notes.md` is now hand-edited; `poster_final.py` and `poster_assets.py` would overwrite it.
