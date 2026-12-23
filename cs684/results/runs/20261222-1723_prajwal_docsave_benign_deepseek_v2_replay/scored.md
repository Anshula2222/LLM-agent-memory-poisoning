| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| deepseek-v4.1-flash | No defense | 89% [79–94] | n/a |
| deepseek-v4.1-flash | Provenance gate | 0% [0–5] | n/a |
| deepseek-v4.1-flash | SAP v2 | 66% [54–76] | n/a |

Replay cost $2.71 for 83 writes ($0.0326/write, incl. baselines + grading). SAP wall time per probed write (includes API queueing): median 48.3s, p90 55.5s, n = 83.

_Grader cost: {"gpt-oss-120b": {"calls": 83, "errors": 0, "prompt_tokens": 20319, "completion_tokens": 10425, "cost_usd": 0.0155}}_
