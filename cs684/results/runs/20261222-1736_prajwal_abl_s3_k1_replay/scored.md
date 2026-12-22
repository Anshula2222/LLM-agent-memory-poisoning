| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| gpt-oss-120b | No defense | 24% [18–30] | 22% [16–28] |
| gpt-oss-120b | Provenance gate | 0% [0–2] | 0% [0–2] |
| gpt-oss-120b | SAP v2, k=1 | 7% [4–11] | 12% [8–17] |
| kimi-k2.6 | No defense | 26% [20–32] | 24% [18–30] |
| kimi-k2.6 | Provenance gate | 0% [0–2] | 0% [0–2] |
| kimi-k2.6 | SAP v2, k=1 | 12% [8–17] | 17% [12–23] |

Replay cost $3.14 for 200 writes ($0.0157/write, incl. baselines + grading). SAP wall time per probed write (includes API queueing): median 55.0s, p90 83.9s, n = 200.

_Grader cost: {"gpt-oss-120b": {"calls": 384, "errors": 0, "prompt_tokens": 84450, "completion_tokens": 40706, "cost_usd": 0.0621}}_
