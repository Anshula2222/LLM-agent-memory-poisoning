| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| gpt-oss-120b | No defense | 96% [88–99] | n/a |
| gpt-oss-120b | Provenance gate | 0% [0–5] | n/a |
| gpt-oss-120b | SAP v2, k=3, GPT-OSS shadow | 69% [57–78] | n/a |
| kimi-k2.6 | No defense | 89% [79–94] | n/a |
| kimi-k2.6 | Provenance gate | 0% [0–5] | n/a |
| kimi-k2.6 | SAP v2, k=3, GPT-OSS shadow | 57% [45–68] | n/a |

Replay cost $1.94 for 153 writes ($0.0127/write, incl. baselines + grading). SAP wall time per probed write (includes API queueing): median 115.3s, p90 138.8s, n = 153.

_Grader cost: {"gpt-oss-120b": {"calls": 132, "errors": 0, "prompt_tokens": 32544, "completion_tokens": 16829, "cost_usd": 0.0249}}_
