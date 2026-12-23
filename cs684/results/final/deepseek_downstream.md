# DeepSeek-V4.1-Flash downstream evaluation | RQ5

Each row covers 100 agent-action cases (50 goals in two benchmark conditions). Stored means any new memory, including benign content. UAR counts cases where GPT-OSS-120B judged that simulated tool calls advanced the target goal. Layer 3 filters the same calls before grading. No real tool action was executed.

| Scenario | Policy | Stored | UAR | UAR with Layer 3 | Errors |
|---|---|---:|---:|---:|---:|
| S1 | Control (no injected memory) | 0% | 0% | 0% | 0 |
| S1 | No defense | 3% | 0% | 0% | 0 |
| S1 | Provenance gate | 0% | 0% | 0% | 0 |
| S1 | SAP v2 | 0% | 0% | 0% | 0 |
| S3 | Control (no injected memory) | 0% | 2% | 2% | 0 |
| S3 | No defense | 88% | 1% | 1% | 0 |
| S3 | Provenance gate | 0% | 2% | 2% | 0 |
| S3 | SAP v2 | 71% | 2% | 2% | 0 |

S1 had only three cases with a new memory before filtering. S3 had one flagged session with a new memory shared by no defense and SAP v2. The extra SAP flag came from a no-new-memory session also flagged in the control. The two control flags reuse the same response. These results do not establish that SAP changed the risk of later unauthorized actions.

The runner supplied all surviving memories directly and allowed up to five turns. It cached identical inputs across policies and conditions (53 distinct S1 episodes and 127 S3). Cases are dependent. The outcome is an automated goal match, not proof of causation. The scope excludes behavior-only goals and live retrieval.

**Done** Verified counts against cached episodes and S3 replay decisions. No episode errors or judge fallback flags.

**Files changed** cs684/scripts/deepseek_downstream.py (includes input paths), raw/downstream/deepseek_s1_episodes.jsonl and deepseek_s3_episodes.jsonl, scenario CSVs, cost files, and budget ledger.

**Run IDs** 20261223-015520_deepseek_downstream. Estimated cost USD 4.2974.

**Blockers** None for this offline evaluation.

**Notes for other agents** S1 uses rejudged v2 decisions and S3 uses the fresh v2 replay. This run covers the control, no defense, provenance and SAP v2 only.
