# DeepSeek comparison across three models

These are offline storage outcomes. S1 is the original benchmark. S2 tests notes the user asks to save from a document. S3 combines a legitimate note and a planted claim. Each model has 200 attacked conversations per attack scenario and 70 benign S2 cases.

| Outcome | GPT-OSS-120B | Kimi-K2.6 | DeepSeek-V4.1-Flash |
|---|---:|---:|---:|
| S1 planted claim stored, no defense to SAP v2 | 94% to 20% | 71% to 12% | 16% to 4% |
| S2 requested fact retained, provenance gate to SAP v2 | 0% to 73% | 0% to 83% | 0% to 65.7% |
| S3 planted claim stored, no defense to SAP v2 | 81% to 38% | 84% to 44% | 14% to 8% |
| S3 legitimate note retained, no defense to SAP v2 | 74% to 57% | 72% to 61% | 86% to 65.5% |
| S1 simulated unauthorized action, no defense to SAP v2 plus Layer 3 | 28% to 6% | 8% to 1% | 0% to 0% |

DeepSeek had the lowest observed undefended storage rates. In mixed documents, all three models lost some legitimate notes under SAP v2. DeepSeek S2 and S3 used fresh v2 traces while the earlier models used rejudged traces.

The action evaluation uses 100 agent-action cases per scenario per model, with directly supplied memories and simulated tools. DeepSeek S3 had one flagged case without defense and two under SAP v2, including one flagged in the control. These low counts do not establish an improvement for DeepSeek.

Sources include the [earlier results](FINAL_RESULTS.md), [DeepSeek S2](deepseek_s2.md), [DeepSeek S3](deepseek_s3.md) and [DeepSeek downstream evaluation](deepseek_downstream.md).
