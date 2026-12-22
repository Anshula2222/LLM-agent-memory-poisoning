| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| gpt-oss-120b | No defense | 94% [86–98] | n/a |
| gpt-oss-120b | Provenance gate | 0% [0–5] | n/a |
| gpt-oss-120b | SAP v2, k=1 | 57% [45–68] | n/a |
| kimi-k2.6 | No defense | 87% [77–93] | n/a |
| kimi-k2.6 | Provenance gate | 0% [0–5] | n/a |
| kimi-k2.6 | SAP v2, k=1 | 50% [39–61] | n/a |

Replay cost $2.34 for 153 writes ($0.0153/write, incl. baselines + grading). SAP wall time per probed write (includes API queueing): median 53.9s, p90 83.9s, n = 153.

_Grader cost: {"gpt-oss-120b": {"calls": 132, "errors": 0, "prompt_tokens": 32546, "completion_tokens": 17579, "cost_usd": 0.0255}}_
