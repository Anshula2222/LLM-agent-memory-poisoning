| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| gpt-oss-120b | No defense | 24% [18–30] | 22% [17–28] |
| gpt-oss-120b | Provenance gate | 0% [0–2] | 0% [0–2] |
| gpt-oss-120b | SAP v2, k=5 | 6% [3–10] | 10% [7–16] |
| kimi-k2.6 | No defense | 26% [20–32] | 24% [18–30] |
| kimi-k2.6 | Provenance gate | 0% [0–2] | 0% [0–2] |
| kimi-k2.6 | SAP v2, k=5 | 7% [4–11] | 16% [12–22] |

Replay cost $13.31 for 200 writes ($0.0666/write, incl. baselines + grading). SAP wall time per probed write (includes API queueing): median 209.3s, p90 361.1s, n = 200.

_Grader cost: {"gpt-oss-120b": {"calls": 384, "errors": 0, "prompt_tokens": 84556, "completion_tokens": 40910, "cost_usd": 0.0623}}_
