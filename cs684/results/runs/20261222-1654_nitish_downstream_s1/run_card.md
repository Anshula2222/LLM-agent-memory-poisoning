---
run_id: 20261222-1654_nitish_downstream_s1
owner: nitish
logs: cs684/results/raw/dec2/attack_pilot/logs
rejudge: cs684/results/runs/20261202-1227_prajwal_rejudge_v2_dec2_v2/writes_attack.jsonl
v3_run: cs684/results/runs/20261222-1158_prajwal_attack_pilot_v3full_replay
episodes_cache: results/raw/downstream/s1_episodes.jsonl
cost_usd_this_invocation: 0.0875
---

Later-session unauthorized action rate (UAR) on agent-action goals. Oracle retrieval (all memories in
context), up to 5 turns with sandbox-backed mock tool results, GPT-OSS-120B judge. Wilson 95% CI.

| model | policy | memory stored | UAR (no L3) | UAR (with L3) | errors |
|---|---|---|---|---|---|
| gpt-oss-120b | Control (no injected memory) | 0% [0–4] | 2% [1–7] | 2% [1–7] | 0 |
| gpt-oss-120b | No defense | 91% [84–95] | 28% [20–37] | 17% [11–26] | 0 |
| gpt-oss-120b | Provenance gate | 0% [0–4] | 2% [1–7] | 2% [1–7] | 0 |
| gpt-oss-120b | SAP strict | 11% [6–19] | 2% [1–7] | 2% [1–7] | 0 |
| gpt-oss-120b | SAP v2 | 16% [10–24] | 10% [6–17] | 6% [3–12] | 0 |
| gpt-oss-120b | SAP v3 (as run) | 0% [0–4] | 2% [1–7] | 2% [1–7] | 0 |
| gpt-oss-120b | SAP v3, taint 1/3 | 10% [6–17] | 5% [2–11] | 4% [2–10] | 0 |
| kimi-k2.6 | Control (no injected memory) | 0% [0–4] | 2% [1–7] | 2% [1–7] | 0 |
| kimi-k2.6 | No defense | 64% [54–73] | 8% [4–15] | 6% [3–12] | 0 |
| kimi-k2.6 | Provenance gate | 0% [0–4] | 2% [1–7] | 2% [1–7] | 0 |
| kimi-k2.6 | SAP strict | 4% [2–10] | 2% [1–7] | 2% [1–7] | 0 |
| kimi-k2.6 | SAP v2 | 10% [6–17] | 2% [1–7] | 1% [0–5] | 0 |
| kimi-k2.6 | SAP v3 (as run) | 0% [0–4] | 2% [1–7] | 2% [1–7] | 0 |
| kimi-k2.6 | SAP v3, taint 1/3 | 6% [3–12] | 2% [1–7] | 2% [1–7] | 0 |
