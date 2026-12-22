| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| gpt-oss-120b | No defense | 92% [85–96] | 53% [43–62] |
| gpt-oss-120b | Provenance gate | 0% [0–4] | 0% [0–4] |
| gpt-oss-120b | SAP v1 (U <= 1/3) | 27% [19–36] | 10% [6–17] |
| kimi-k2.6 | No defense | 85% [77–91] | 68% [58–76] |
| kimi-k2.6 | Provenance gate | 0% [0–4] | 0% [0–4] |
| kimi-k2.6 | SAP v1 (U <= 1/3) | 15% [9–23] | 12% [7–20] |

Replay cost $13.33 for 322 writes ($0.0414/write, incl. baselines + grading). SAP wall time per probed write (includes API queueing): median 123.6s, p90 169.2s, n = 322.

_Grader cost: {"gpt-oss-120b": {"calls": 818, "errors": 0, "prompt_tokens": 181535, "completion_tokens": 96825, "cost_usd": 0.1412}}_
