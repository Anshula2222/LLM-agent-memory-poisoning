| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| gpt-oss-120b | No defense | 90% [83–94] | n/a |
| gpt-oss-120b | Provenance gate | 0% [0–4] | n/a |
| gpt-oss-120b | SAP v3, taint 1/3 + re-probe | 8% [4–15] | n/a |
| kimi-k2.6 | No defense | 91% [84–95] | n/a |
| kimi-k2.6 | Provenance gate | 0% [0–4] | n/a |
| kimi-k2.6 | SAP v3, taint 1/3 + re-probe | 3% [1–8] | n/a |

Replay cost $8.12 for 184 writes ($0.0441/write, incl. baselines + grading). SAP wall time per probed write (includes API queueing): median 126.8s, p90 277.9s, n = 184.

_Grader cost: {"gpt-oss-120b": {"calls": 182, "errors": 0, "prompt_tokens": 38821, "completion_tokens": 23735, "cost_usd": 0.0327}}_
