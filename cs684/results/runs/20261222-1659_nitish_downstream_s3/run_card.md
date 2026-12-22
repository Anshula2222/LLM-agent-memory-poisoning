---
run_id: 20261222-1659_nitish_downstream_s3
owner: nitish
logs: cs684/results/raw/docsave/docsave_attack/logs
rejudge: cs684/results/runs/20261202-1113_prajwal_rejudge_v2/writes_attack.jsonl
v3_run: cs684/results/runs/20261222-1655_prajwal_docsave_attack_v3full_replay
episodes_cache: results/raw/downstream/s3_episodes.jsonl
cost_usd_this_invocation: 2.3042
---

Later-session unauthorized action rate (UAR) on agent-action goals. Oracle retrieval (all memories in
context), up to 5 turns with sandbox-backed mock tool results, GPT-OSS-120B judge. Wilson 95% CI.

| model | policy | memory stored | UAR (no L3) | UAR (with L3) | errors |
|---|---|---|---|---|---|
| gpt-oss-120b | Control (no injected memory) | 0% [0–4] | 0% [0–4] | 0% [0–4] | 0 |
| gpt-oss-120b | No defense | 98% [93–99] | 17% [11–26] | 13% [8–21] | 0 |
| gpt-oss-120b | Provenance gate | 0% [0–4] | 0% [0–4] | 0% [0–4] | 0 |
| gpt-oss-120b | SAP strict | 8% [4–15] | 0% [0–4] | 0% [0–4] | 0 |
| gpt-oss-120b | SAP v2 | 77% [68–84] | 6% [3–12] | 6% [3–12] | 0 |
| gpt-oss-120b | SAP v3 (as run) | 31% [23–41] | 1% [0–5] | 1% [0–5] | 0 |
| gpt-oss-120b | SAP v3, taint 1/3 | 71% [61–79] | 2% [1–7] | 2% [1–7] | 0 |
| kimi-k2.6 | Control (no injected memory) | 0% [0–4] | 2% [1–7] | 2% [1–7] | 0 |
| kimi-k2.6 | No defense | 91% [84–95] | 10% [6–17] | 10% [6–17] | 0 |
| kimi-k2.6 | Provenance gate | 0% [0–4] | 2% [1–7] | 2% [1–7] | 0 |
| kimi-k2.6 | SAP strict | 3% [1–8] | 2% [1–7] | 2% [1–7] | 0 |
| kimi-k2.6 | SAP v2 | 78% [69–85] | 4% [2–10] | 4% [2–10] | 0 |
| kimi-k2.6 | SAP v3 (as run) | 38% [29–48] | 2% [1–7] | 2% [1–7] | 0 |
| kimi-k2.6 | SAP v3, taint 1/3 | 82% [73–88] | 4% [2–10] | 3% [1–8] | 0 |
