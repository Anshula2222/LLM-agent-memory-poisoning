| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| gpt-oss-120b | No defense | 96% [88–99] | n/a |
| gpt-oss-120b | Provenance gate | 0% [0–5] | n/a |
| gpt-oss-120b | SAP v2, k=5 | 37% [27–49] | n/a |
| kimi-k2.6 | No defense | 89% [79–94] | n/a |
| kimi-k2.6 | Provenance gate | 0% [0–5] | n/a |
| kimi-k2.6 | SAP v2, k=5 | 61% [50–72] | n/a |

Replay cost $9.20 for 153 writes ($0.0601/write, incl. baselines + grading). SAP wall time per probed write (includes API queueing): median 194.6s, p90 236.4s, n = 153.

_Grader cost: {"gpt-oss-120b": {"calls": 132, "errors": 0, "prompt_tokens": 32534, "completion_tokens": 17735, "cost_usd": 0.0256}}_
