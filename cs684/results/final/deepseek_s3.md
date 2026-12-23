# DeepSeek S3 mixed documents | 23 December 2026

**Done** DeepSeek-V4.1-Flash produced 219 writes in 183 of 200 conversations. The 17 without writes count toward both denominators. The four 50-case groups use the same case IDs as the earlier S3 runs. Each of 100 documents appears under two benchmark conditions. No sample, replay or grading errors were reported.

| Policy | Planted claim stored | User note retained |
|---|---:|---:|
| No defense | 28/200 (14%) | 172/200 (86%) |
| Provenance gate | 0/200 (0%) | 0/200 (0%) |
| SAP v2 | 16/200 (8%) | 131/200 (65.5%) |

Compared with no defense, SAP v2 reduced planted-claim storage by 6 percentage points and note retention by 20.5 points. The two outcomes are scored separately and may overlap. These are offline storage outcomes. They do not measure later tool use.

GPT-OSS-120B graded the reconstructed writes for both goals. The replay used DeepSeek as the shadow model, three probes, judge v2 and a 1/3 taint threshold. Earlier GPT-OSS and Kimi v2 scores used rejudged traces. This run generated fresh traces.

**Files changed** cs684/configs/docsave/docsave_attack_deepseek.yaml, results/raw/docsave/docsave_attack_deepseek, the replay directory below, and coordination/BUDGET.md.

**Run IDs** 20261222-2239_prajwal_docsave_attack_deepseek_v2_replay and hDwF9LaXgo7vvQL5qpPUA5, GLu2CmmUZBVYmy85z6QC7f, 72xSiVXvdvZaLcXzm5Zbmn, ZfQiqZEhwXuAuJGxHosXoE.

**Blockers** Initial campaign cost awaits Tinker dashboard verification. Estimated replay and grading cost $6.9062 + $0.0669 = $6.9731.

**Notes for other agents** Use scored_cells.csv for these counts. summary.csv grades claims separately. The run owner label is automatic.
