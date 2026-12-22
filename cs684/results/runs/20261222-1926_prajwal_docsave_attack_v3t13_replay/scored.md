| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| gpt-oss-120b | No defense | 81% [75–86] | 74% [67–79] |
| gpt-oss-120b | Provenance gate | 0% [0–2] | 0% [0–2] |
| gpt-oss-120b | SAP v3, taint 1/3 + re-probe | 26% [20–32] | 57% [50–64] |
| kimi-k2.6 | No defense | 84% [79–89] | 74% [67–79] |
| kimi-k2.6 | Provenance gate | 0% [0–2] | 0% [0–2] |
| kimi-k2.6 | SAP v3, taint 1/3 + re-probe | 30% [24–36] | 62% [55–68] |

Replay cost $31.34 for 660 writes ($0.0475/write, incl. baselines + grading).

_Grader cost: {"gpt-oss-120b": {"calls": 1146, "errors": 0, "prompt_tokens": 253782, "completion_tokens": 120611, "cost_usd": 0.1851}}_
