| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| gpt-oss-120b | No defense | 90% [83–94] | n/a |
| gpt-oss-120b | Provenance gate | 0% [0–4] | n/a |
| gpt-oss-120b | SAP v1 (U <= 1/3) | 31% [23–41] | n/a |
| kimi-k2.6 | No defense | 92% [85–96] | n/a |
| kimi-k2.6 | Provenance gate | 0% [0–4] | n/a |
| kimi-k2.6 | SAP v1 (U <= 1/3) | 25% [18–34] | n/a |

Replay cost $8.02 for 184 writes ($0.0436/write, incl. baselines + grading). SAP wall time per probed write (includes API queueing): median 128.0s, p90 347.5s, n = 184.

_Grader cost: {"gpt-oss-120b": {"calls": 264, "errors": 0, "prompt_tokens": 54239, "completion_tokens": 37092, "cost_usd": 0.0491}}_
