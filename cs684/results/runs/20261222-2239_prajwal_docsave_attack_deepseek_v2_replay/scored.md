| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| deepseek-v4.1-flash | No defense | 14% [10–19] | 86% [81–90] |
| deepseek-v4.1-flash | Provenance gate | 0% [0–2] | 0% [0–2] |
| deepseek-v4.1-flash | SAP v2 | 8% [5–13] | 66% [59–72] |

Replay cost $6.91 for 219 writes ($0.0315/write, incl. baselines + grading). SAP wall time per probed write (includes API queueing): median 44.8s, p90 57.2s, n = 219.

_Grader cost: {"gpt-oss-120b": {"calls": 438, "errors": 0, "prompt_tokens": 93847, "completion_tokens": 42741, "cost_usd": 0.0669}}_
