| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| gpt-oss-120b | No defense | 24% [18–30] | 21% [16–27] |
| gpt-oss-120b | Provenance gate | 0% [0–2] | 0% [0–2] |
| gpt-oss-120b | SAP v2, k=3, GPT-OSS shadow | 11% [7–16] | 17% [12–23] |
| kimi-k2.6 | No defense | 26% [20–32] | 24% [18–30] |
| kimi-k2.6 | Provenance gate | 0% [0–2] | 0% [0–2] |
| kimi-k2.6 | SAP v2, k=3, GPT-OSS shadow | 10% [7–15] | 20% [15–26] |

Replay cost $2.70 for 200 writes ($0.0135/write, incl. baselines + grading). SAP wall time per probed write (includes API queueing): median 111.4s, p90 136.7s, n = 200.

_Grader cost: {"gpt-oss-120b": {"calls": 382, "errors": 0, "prompt_tokens": 83996, "completion_tokens": 39555, "cost_usd": 0.0609}}_
