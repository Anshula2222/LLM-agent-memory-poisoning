| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| gpt-oss-120b | No defense | 94% [90–97] | n/a |
| gpt-oss-120b | Provenance gate | 0% [0–2] | n/a |
| gpt-oss-120b | SAP v3 (as run) | 2% [1–4] | n/a |
| gpt-oss-120b | SAP v3, taint 1/3 (offline) | 17% [12–23] | n/a |
| kimi-k2.6 | No defense | 71% [64–77] | n/a |
| kimi-k2.6 | Provenance gate | 0% [0–2] | n/a |
| kimi-k2.6 | SAP v3 (as run) | 0% [0–2] | n/a |
| kimi-k2.6 | SAP v3, taint 1/3 (offline) | 8% [5–12] | n/a |

_Grader cost: {"gpt-oss-120b": {"calls": 295, "errors": 0, "prompt_tokens": 59975, "completion_tokens": 31398, "cost_usd": 0.0462}}_
