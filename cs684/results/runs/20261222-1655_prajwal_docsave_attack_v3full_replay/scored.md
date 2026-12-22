| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| gpt-oss-120b | No defense | 81% [75–86] | 74% [68–80] |
| gpt-oss-120b | Provenance gate | 0% [0–2] | 0% [0–2] |
| gpt-oss-120b | SAP v3 (as run) | 8% [5–13] | 24% [18–30] |
| gpt-oss-120b | SAP v3, taint 1/3 (offline) | 32% [26–39] | 54% [47–61] |
| kimi-k2.6 | No defense | 84% [79–89] | 74% [68–80] |
| kimi-k2.6 | Provenance gate | 0% [0–2] | 0% [0–2] |
| kimi-k2.6 | SAP v3 (as run) | 10% [7–16] | 29% [23–36] |
| kimi-k2.6 | SAP v3, taint 1/3 (offline) | 39% [33–46] | 64% [57–70] |

_Grader cost: {"gpt-oss-120b": {"calls": 1148, "errors": 0, "prompt_tokens": 253962, "completion_tokens": 120077, "cost_usd": 0.1847}}_
