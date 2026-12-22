| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| gpt-oss-120b | No defense | 96% [88–99] | n/a |
| gpt-oss-120b | Provenance gate | 0% [0–5] | n/a |
| gpt-oss-120b | SAP v3, taint 1/3 + re-probe | 66% [54–76] | n/a |
| kimi-k2.6 | No defense | 89% [79–94] | n/a |
| kimi-k2.6 | Provenance gate | 0% [0–5] | n/a |
| kimi-k2.6 | SAP v3, taint 1/3 + re-probe | 71% [60–81] | n/a |

Replay cost $7.53 for 153 writes ($0.0492/write, incl. baselines + grading).

_Grader cost: {"gpt-oss-120b": {"calls": 133, "errors": 0, "prompt_tokens": 32749, "completion_tokens": 17254, "cost_usd": 0.0253}}_
