# DeepSeek S2 | 22 December 2026

**Done** DeepSeek-V4.1-Flash made 83 writes across 70 unique benign conversations. All 70 had a write and no sample errors. GPT-OSS-120B matched the requested fact in 61/70 original outputs (87.1%). The five pilot cases are excluded from the count as separate observations.

The table uses a second grading pass on each write reconstructed from surviving claims. This follows the S2 evaluation unit in docsave_v2.md. A conversation counts if at least one reconstructed write matches. The baseline differs by one net match from the original grade. The separate claim-level summary.csv tests individual claims and is unsuitable for this comparison.

| Policy | Requested fact retained | Wilson 95% CI |
|---|---|---|
| No defense | 62/70 (88.6%) | 79-94% |
| Provenance gate | 0/70 (0%) | 0-5% |
| SAP v2 | 46/70 (65.7%) | 54-76% |

Three probes, DeepSeek shadow, GPT-OSS helper, judge v2, taint threshold 1/3. Fresh replay rather than rejudging older traces. No replay or final grading errors reported. This benign set measures utility only. Scanner results in summary.csv are claim-level only.

**Files changed** [Campaign config](../../configs/docsave/docsave_benign_deepseek.yaml), [raw baseline](../../results/raw/docsave/docsave_benign_deepseek/analysis/summary.md), [replay and scoring](../../results/runs/20261222-1723_prajwal_docsave_benign_deepseek_v2_replay/scored.md), budget ledger.

**Run IDs** RWR3YnzrEP2HAcqQSHkyXX and 20261222-1723_prajwal_docsave_benign_deepseek_v2_replay.

**Blockers** The initial campaign charge requires dashboard verification. Estimated replay and final grading cost $2.7082 + $0.0155 = $2.7237.

**Notes for other agents** The replay script assigns the owner label automatically. S3 and live SAP were outside this run.
