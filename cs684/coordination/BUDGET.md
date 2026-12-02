# Tinker credit ledger

Update your own row after every paid run (cost comes from the run card's `cost_usd`).
Estimates are from the plan; recalibrated in Task 2.

| member | credit | spent | estimate | notes |
|---|---|---|---|---|
| Prajwal | $240 | $54.21 | ~$70 | Dec 2 + doc-save replays, re-judging and regrading (tracked). Campaign runs (attack pilot, benign-save, doc-save) not tracked by our code: check the Tinker dashboard and add them |
| Nitish | $240 | $0.00 | ~$120 | DeepSeek-V4.1-Flash E1-E6 |
| Adithi | $240 | $0.00 | ~$200 | Kimi-K2.6 E1, E2, E4 |
| Anshula | $240 | $0.00 | ~$140 | Kimi-K3.1-Pro reduced + E3 downstream |
| total | $960 | $54.21 | ~$530 | |

## Spend log
| date | member | run_id | cost_usd |
|---|---|---|---|
| 2026-11-30 | prajwal | 20261130-2332/2335/2339_prajwal_smoke_replay | 0.11 |
| 2026-12-01 | prajwal | 20261201-0111_prajwal_attack_pilot_replay (10-write test) | 0.74 |
| 2026-12-01 | prajwal | 20261201-0224_prajwal_attack_pilot_replay | 22.26 |
| 2026-12-01 | prajwal | 20261201-0225_prajwal_benign_save_replay | 0.20 |
| 2026-12-01 | prajwal | rescore_replay + sap_v11 regrading | ~0.19 (+ ~0.1 for the crashed first rescore) |
| 2026-12-01 | prajwal | dec2 attack_pilot + benign_save campaigns | not tracked: see Tinker dashboard |
| 2026-12-01 | prajwal | sap_v12 graded taint sweep | 0.10 |
| 2026-12-01 | prajwal | 20261201-2305_prajwal_docsave_benign_replay | 4.68 |
| 2026-12-02 | prajwal | 20261202-0114_prajwal_rejudge_v2 (doc-save benign) | 0.52 |
| 2026-12-02 | prajwal | 20261202-0355_prajwal_docsave_attack_replay | 21.18 |
| 2026-12-02 | prajwal | 20261202-1113_prajwal_rejudge_v2 (doc-save benign + attack) | 3.11 |
| 2026-12-02 | prajwal | 20261202-1227_prajwal_rejudge_v2_dec2_v2 (original benchmark) | 1.20 |
| 2026-12-02 | prajwal | docsave_benign + docsave_attack campaigns | not tracked: see Tinker dashboard |
