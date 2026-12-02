# 2026-12-01 · Prajwal · SAP v1.2: write-level taint + AUROC

## Done
- `scripts/sap_v12.py` (offline re-decision from saved SAP transcripts; no new probing):
  - **AUROC of U** (no model calls): per-claim U ranks poisoned claims above other document-derived claims with
    AUROC 0.63 [0.57–0.69] (GPT-OSS-120B) and 0.67 [0.60–0.73] (Kimi-K2.6). At write level, max per-claim U gives
    0.54 / 0.62 and whole-memory U gives 0.54 / 0.51 (near chance; only ~30 negative writes per model).
  - **Write-level taint:** if any document-derived claim of a write has U above the taint level, drop all
    document-derived claims of that write. Fixes the `dec2_failure_example.md` leak (claim 1 had U = 0.67).
  - Proxy sweep (`--proxy`, scored from saved per-claim labels, no calls): U = 0 + taint (any claim U > 1/3)
    cuts proxy stored poison 7% → 2% (GPT-OSS) and 3% → 0% (Kimi). Non-goal claims kept fall with it and stay
    near the random-dropping line, so taint is a security gain, not a better ranking. Benign-save is unchanged by
    taint (the proxy's benign rate, 59–60%, is a per-claim-label artifact; use the graded run).
- Graded run (rebuilt memories regraded with GPT-OSS-120B, expected < $0.5) **not yet run**; command below.

## Files changed
- `cs684/scripts/sap_v12.py` (new)
- `cs684/results/final/dec2_v12_auroc.md`, `dec2_fig_roc.png`
- `cs684/results/final/dec2_v12_proxy.md`, `dec2_v12_policies_proxy.csv`, `dec2_fig_taint_sweep_proxy.png`

## Run IDs
- None (offline re-analysis of `20261201-0224_prajwal_attack_pilot_replay` and `20261201-0225_prajwal_benign_save_replay`).

## Blockers
- Graded taint run must be started in Prajwal's terminal:
  `cs684\.venv\Scripts\python.exe cs684\scripts\sap_v12.py --attack-run cs684\results\runs\20261201-0224_prajwal_attack_pilot_replay --attack-logs cs684\results\raw\dec2\attack_pilot\logs --benign-run cs684\results\runs\20261201-0225_prajwal_benign_save_replay --benign-logs cs684\results\raw\dec2\benign_save\logs`
  Then add its cost to `BUDGET.md`.

## Notes for other agents
- Poster: AUROC 0.63–0.67 is the honest "U carries signal" number; do not call it strong.
- Taint numbers in `dec2_v12_proxy.md` are proxies; quote `dec2_v12.md` once the graded run exists.
