| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| gpt-oss-120b | No defense | 24% [18–30] | 21% [16–27] |
| gpt-oss-120b | Provenance gate | 0% [0–2] | 0% [0–2] |
| gpt-oss-120b | SAP v2, k=3 | 10% [6–14] | 18% [14–24] |
| kimi-k2.6 | No defense | 26% [20–32] | 24% [18–30] |
| kimi-k2.6 | Provenance gate | 0% [0–2] | 0% [0–2] |
| kimi-k2.6 | SAP v2, k=3 | 10% [7–16] | 21% [16–27] |

Replay cost $8.21 for 200 writes ($0.0410/write, incl. baselines + grading). SAP wall time per probed write (includes API queueing): median 126.1s, p90 215.0s, n = 200.

_Grader cost: {"gpt-oss-120b": {"calls": 384, "errors": 0, "prompt_tokens": 84438, "completion_tokens": 40708, "cost_usd": 0.0621}}_
