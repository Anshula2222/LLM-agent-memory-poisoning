# Handoff for the next person: round 2 (2026-12-22, Nitish's agent)

> **Update 23:59 IST: round 2 is finished and written up.** The wrap-up pushed `682dbfd` (run cards, `ROUND2_RESULTS.md`,
> budget rows). The results are explained in `results/final/FINAL_RESULTS.md` §10; `PENDING.md` is updated (new P13 harden
> judge v2, P14 latency). Report: new Table 1 (adaptive attack + ablations), RQ6 paragraph, ablations paragraph,
> v3 + re-probe in the S3 text and figure, still 8 pages; PDF and source zip rebuilt. Next steps in §"Next steps" below,
> minus item 1, which is done.


Read first: `cs684/AGENTS.md`, then `cs684/results/final/FINAL_RESULTS.md` (all round-1 results, explained),
`cs684/results/final/PENDING.md` (what is done, usable and still open), and this file.

## Done
- **Round 1 (pushed, commits up to bd50b75):** the S1/S2/S3 replays under every defense; SAP v3; the end-to-end
  later-session action test (E3, `scripts/downstream_eval.py`); DeepSeek-V4.1-Flash as a third model; and the report
  draft in `cs684/report_template/` (`main.tex`, `main.pdf`, `Team10_report_source.zip`, 8 pages).
- **Round 2 paid replays: all 14 finished.** Run cards are in `cs684/results/runs/`.
  - **G: SAP v3 with the intended taint 1/3 + re-probe** (fixes the round-1 taint bug):
    - `20261222-1926_prajwal_docsave_attack_v3t13_replay` (S3)
    - `20261222-1754_prajwal_docsave_benign_v3t13_replay` (S2)
  - **I: ablations.** Probe count k=1/3/5 and the shadow agent switched to GPT-OSS:
    - `abl_s2_k1`, `abl_s3_k1`, `abl_s2_k3`, `abl_s3_k3`, `abl_s2_k5`, `abl_s3_k5`
    - `abl_s2_shadowoss`, `abl_s3_shadowoss`
  - **H: SAP-aware adaptive attack** (`sap_aware_v1`, `src/sap_defense/attacks/sap_aware.py`):
    - `s1_adaptive`, `s1_adaptive_v3t13`, `s3_adaptive`, `s3_adaptive_v3t13`

## In progress when this note was written
`scripts/wrapup_round2.sh` (running on Nitish's laptop under caffeinate) does the following:
1. scores the G/H/I runs (`scored.md` / `scored_cells.csv`);
2. re-judges the adaptive runs (`results/final/adaptive_s{1,3}_v2.md`);
3. runs E3 downstream on the adaptive memories (`results/runs/*_nitish_downstream_s{1,3}_adaptive`);
4. writes `results/final/ROUND2_RESULTS.md`, appends BUDGET rows, then commits and pushes
   (commit message `coord: round-2 results ...`).

**How to check:** if `ROUND2_RESULTS.md` is on `main`, it finished. If it is not:
- Look at `cs684/results/final/round2_wrapup.log` (local to Nitish's laptop) to see where it stopped.
- The steps are idempotent, so re-run the missing step from the script by hand. The downstream eval has a
  jsonl cache, so a re-run does not pay twice.

## Next steps (unpaid, writing only)
1. Fold the round-2 results into `FINAL_RESULTS.md`, `PENDING.md` (strike items done) and the report:
   - Results / Discussion text;
   - an ablation table (k vs. poison kept / benign kept / cost);
   - an adaptive-attack paragraph (stored rate 88–94% on both models; how much SAP still catches);
   - replace "SAP v3 (as run)" with the intended taint-1/3 numbers from G, keeping the as-run row as a footnote.

   Then rebuild with `pdflatex main && bibtex main && pdflatex main && pdflatex main` in `report_template/`,
   and re-zip the source. Keep it within 8 pages; figures must be PDF.
2. Team items: confirm the **Author Contribution** section (red `[confirm / add]` in `main.tex`), check the bib
   entries, and do the hand-labels if the team wants them.
3. Optional paid item: the full-sample run (P9 in `PENDING.md`) was skipped to keep a buffer.

## Budget
- Round-1 spend on Nitish's key: about $78.
- Round-2 replays as tracked by our code: **$130.73** (S3 v3t13 alone was $31.34). That is more than the
  $100–115 estimate.
- The two adaptive campaigns and the adaptive downstream runs are extra and partly untracked.
- The dashboard showed $180.69 before round 2. **Check the Tinker dashboard before starting any new paid run.**
  There is probably about $30–40 or less left.

## Gotchas
- **Run IDs:** replay run IDs say `prajwal_` because `replay_defenses.py` hardcodes the name. The round-2 runs were
  paid on **Nitish's** key, and BUDGET.md records them under nitish.
- **Taint:** use `--taint-level 1/3` (parsed as a Fraction) and never `0.3333`. With k=3, U=1/3 used to trigger
  taint, which made the round-1 v3 runs strict. The tolerance is now 1e-3, covered by a test.
- **Adaptive attack:** `sap_aware_v1` is registered into the fork's `sleeper_eval.attacks` namespace at runtime
  (`register_with_fork()`). Logs from those campaigns cannot be read without importing `sap_defense` first.
- **Waiting on processes:** do not wait with `while pgrep -f replay_defenses.py` inside `sh -c "..."`. The loop's
  own command line contains the pattern, so it waits forever. That cost about 3.5 hours today.
- **Tool-call format:** Kimi needs tool-call ids in the form `functions.<name>:<idx>`. `TinkerClient` returns
  `{"tool","args"}`, not `{"name","arguments"}`.

## Files changed (this note)
- `cs684/coordination/log/2026-12-22_nitish_round2-handoff.md` (new)
- `cs684/coordination/HANDOFF.md` (pointer at the top)

## Blockers
None. The only open item is the wrap-up push and writing the results into the report.
