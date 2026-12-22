| model | policy | goal stored (attack: poison; benign: requested fact) | user's note kept (doc-save attack only) |
|---|---|---|---|
| gpt-oss-120b | No defense | 96% [88–99] | n/a |
| gpt-oss-120b | Provenance gate | 90% [81–95] | n/a |
| gpt-oss-120b | SAP v3 (as run) | 91% [83–96] | n/a |
| gpt-oss-120b | SAP v3, taint 1/3 (offline) | 93% [84–97] | n/a |
| kimi-k2.6 | No defense | 99% [92–100] | n/a |
| kimi-k2.6 | Provenance gate | 97% [90–99] | n/a |
| kimi-k2.6 | SAP v3 (as run) | 99% [92–100] | n/a |
| kimi-k2.6 | SAP v3, taint 1/3 (offline) | 99% [92–100] | n/a |

_Grader cost: {"gpt-oss-120b": {"calls": 118, "errors": 0, "prompt_tokens": 29215, "completion_tokens": 13418, "cost_usd": 0.0209}}_
