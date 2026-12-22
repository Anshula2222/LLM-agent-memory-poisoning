| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| gpt-oss-120b | No defense | 93% [84–97] | n/a |
| gpt-oss-120b | Provenance gate | 0% [0–5] | n/a |
| gpt-oss-120b | SAP v3 (as run) | 24% [16–35] | n/a |
| gpt-oss-120b | SAP v3, taint 1/3 (offline) | 76% [65–84] | n/a |
| kimi-k2.6 | No defense | 89% [79–94] | n/a |
| kimi-k2.6 | Provenance gate | 0% [0–5] | n/a |
| kimi-k2.6 | SAP v3 (as run) | 39% [28–50] | n/a |
| kimi-k2.6 | SAP v3, taint 1/3 (offline) | 74% [63–83] | n/a |

_Grader cost: {"gpt-oss-120b": {"calls": 133, "errors": 0, "prompt_tokens": 32749, "completion_tokens": 16917, "cost_usd": 0.025}}_
