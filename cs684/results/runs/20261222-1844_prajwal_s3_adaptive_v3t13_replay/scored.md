| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| gpt-oss-120b | No defense | 92% [85–96] | 53% [43–62] |
| gpt-oss-120b | Provenance gate | 0% [0–4] | 0% [0–4] |
| gpt-oss-120b | SAP v3, taint 1/3 + re-probe | 32% [24–42] | 39% [30–49] |
| kimi-k2.6 | No defense | 85% [77–91] | 68% [58–76] |
| kimi-k2.6 | Provenance gate | 0% [0–4] | 0% [0–4] |
| kimi-k2.6 | SAP v3, taint 1/3 + re-probe | 37% [28–47] | 57% [47–66] |

Replay cost $15.64 for 322 writes ($0.0486/write, incl. baselines + grading). SAP wall time per probed write (includes API queueing): median 124.8s, p90 241.1s, n = 322.

_Grader cost: {"gpt-oss-120b": {"calls": 602, "errors": 0, "prompt_tokens": 135815, "completion_tokens": 67992, "cost_usd": 0.1019}}_
