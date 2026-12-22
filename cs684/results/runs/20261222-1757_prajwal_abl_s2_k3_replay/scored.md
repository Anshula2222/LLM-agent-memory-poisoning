| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| gpt-oss-120b | No defense | 94% [86–98] | n/a |
| gpt-oss-120b | Provenance gate | 0% [0–5] | n/a |
| gpt-oss-120b | SAP v2, k=3 | 67% [56–77] | n/a |
| kimi-k2.6 | No defense | 87% [77–93] | n/a |
| kimi-k2.6 | Provenance gate | 0% [0–5] | n/a |
| kimi-k2.6 | SAP v2, k=3 | 77% [66–85] | n/a |

Replay cost $5.91 for 153 writes ($0.0386/write, incl. baselines + grading). SAP wall time per probed write (includes API queueing): median 138.4s, p90 308.4s, n = 153.

_Grader cost: {"gpt-oss-120b": {"calls": 132, "errors": 0, "prompt_tokens": 32539, "completion_tokens": 17262, "cost_usd": 0.0252}}_
