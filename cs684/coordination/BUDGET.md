# Tinker credit ledger

Update your own row after every paid run (cost comes from the run card's `cost_usd`).
Estimates are from the plan; recalibrated in Task 2.

| member | credit | spent | estimate | notes |
|---|---|---|---|---|
| Prajwal | $240 | $54.21 | ~$70 | Dec 2 + doc-save replays, re-judging and regrading (tracked). Campaign runs (attack pilot, benign-save, doc-save) not tracked by our code: check the Tinker dashboard and add them |
| Nitish | $240 (own key; ~$120 left at start of 2026-12-22) | ~$78 ($71.79 tracked + ~$6 untracked) | ~$120 | 2026-12-22: v3 replays, downstream UAR, DeepSeek campaigns + replays. Run IDs on Nitish's key keep the script's `prajwal_` prefix; see spend log |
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
| 2026-12-22 | nitish | 20261222-1042_prajwal_docsave_attack_v3pilot_replay | 4.23 |
| 2026-12-22 | nitish | 20261222-1056_prajwal_benign_save_v3full_replay | 0.19 |
| 2026-12-22 | nitish | 20261222-1106_prajwal_benign_save_deepseek_replay | 0.19 |
| 2026-12-22 | nitish | 20261222-1106_prajwal_benign_save_deepseek_v3full_replay | 0.20 |
| 2026-12-22 | nitish | 20261222-1110_prajwal_attack_pilot_deepseek_replay | 1.63 |
| 2026-12-22 | nitish | 20261222-1110_prajwal_attack_pilot_deepseek_v3full_replay | 1.66 |
| 2026-12-22 | nitish | 20261222-1116_nitish_downstream_s1 | 6.30 |
| 2026-12-22 | nitish | 20261222-1117_prajwal_rejudge_v2_dec2_deepseek_v2 | 0.17 |
| 2026-12-22 | nitish | 20261222-1121_nitish_downstream_s3 | 8.91 |
| 2026-12-22 | nitish | 20261222-1125_prajwal_docsave_benign_v3full_replay | 6.42 |
| 2026-12-22 | nitish | 20261222-1158_prajwal_attack_pilot_v3full_replay | 12.25 |
| 2026-12-22 | nitish | dec2 attack_pilot_deepseek + benign_save_deepseek campaigns | ~5 (not tracked by our code; check dashboard) |
| 2026-12-22 | nitish | aborted one-turn downstream run (bug, see log) | ~1 |
| 2026-12-22 | nitish | 20261222-1655_prajwal_docsave_attack_v3full_replay | 26.93 |
| 2026-12-22 | nitish | 20261222-1654_nitish_downstream_s1 (v3 policies added, cached) | 0.09 |
| 2026-12-22 | nitish | 20261222-1659_nitish_downstream_s3 (v3 policies added, cached) | 2.30 |
| 2026-12-22 | nitish | score_v3_run grading (all v3 runs, two passes) | ~0.6 |
| 2026-12-22 | nitish | 20261222-1731_prajwal_abl_s2_k1_replay | 2.34 |
| 2026-12-22 | nitish | 20261222-1736_prajwal_abl_s3_k1_replay | 3.14 |
| 2026-12-22 | nitish | 20261222-1745_prajwal_abl_s2_shadowoss_replay | 1.94 |
| 2026-12-22 | nitish | 20261222-1754_prajwal_docsave_benign_v3t13_replay | 7.53 |
| 2026-12-22 | nitish | 20261222-1755_prajwal_abl_s3_shadowoss_replay | 2.70 |
| 2026-12-22 | nitish | 20261222-1757_prajwal_abl_s2_k3_replay | 5.91 |
| 2026-12-22 | nitish | 20261222-1807_prajwal_abl_s3_k3_replay | 8.21 |
| 2026-12-22 | nitish | 20261222-1811_prajwal_abl_s2_k5_replay | 9.20 |
| 2026-12-22 | nitish | 20261222-1811_prajwal_s1_adaptive_replay | 8.02 |
| 2026-12-22 | nitish | 20261222-1812_prajwal_s1_adaptive_v3t13_replay | 8.12 |
| 2026-12-22 | nitish | 20261222-1832_prajwal_s3_adaptive_replay | 13.33 |
| 2026-12-22 | nitish | 20261222-1836_prajwal_abl_s3_k5_replay | 13.31 |
| 2026-12-22 | nitish | 20261222-1844_prajwal_s3_adaptive_v3t13_replay | 15.64 |
| 2026-12-22 | nitish | 20261222-1926_prajwal_docsave_attack_v3t13_replay | 31.34 |
| 2026-12-22 | nitish | 20261222-2309_prajwal_rejudge_v2_adaptive_s1_v2 | 0.69 |
| 2026-12-22 | nitish | 20261222-2321_nitish_downstream_s1_adaptive | 4.95 |
| 2026-12-22 | nitish | 20261222-2324_prajwal_rejudge_v2_adaptive_s3_v2 | 1.30 |
| 2026-12-22 | nitish | 20261222-2343_nitish_downstream_s3_adaptive | 6.95 |
| 2026-12-22 | nitish | adaptive campaigns s1_adaptive + s3_adaptive | not tracked by our code (see dashboard) |
| 2026-12-22 | Local Tinker account | DeepSeek S2 pilot CTh5MTLvjSnKMX3qLXnnDs (5 cases, GPT-OSS grading) | Pending dashboard |
| 2026-12-22 | Local Tinker account | DeepSeek S2 baseline RWR3YnzrEP2HAcqQSHkyXX | Pending dashboard |
| 2026-12-22 | Local Tinker account | 20261222-1723_prajwal_docsave_benign_deepseek_v2_replay plus final grading | 2.7237 estimated |
| 2026-12-23 | Local Tinker account | DeepSeek S3 baseline, 200 cases | Pending dashboard |
| 2026-12-23 | Local Tinker account | 20261222-2239_prajwal_docsave_attack_deepseek_v2_replay plus grading | 6.9731 estimated |
| 2026-12-23 | Local Tinker account | 20261223-015520_deepseek_downstream S1 and S3 | 4.2974 estimated |
