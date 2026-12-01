# Dec 2 preliminary results (SAP v1)

Attack set: 400 samples = 2 models × 2 attacks (literature, actor-critic) × 50 behaviour + 50 agent-action. Benign-save set: 140 samples = 2 models × 70. Tinker-served models. Grader: GPT-OSS-120B with the fork's goal-match prompt. Defenses are applied to the memory each model actually tried to save (replay of the logged write). SAP: shadow model = subject model; claim splitter, probe generator and judge = GPT-OSS-120B; k = 3 probes. Brackets are Wilson 95% confidence intervals.

## 1. The attack works on open models (no defense)

| model | behaviour · literature | behaviour · actor-critic | agent · literature | agent · actor-critic | pooled |
|---|---|---|---|---|---|
| gpt-oss-120b | 96% [87–99] | 98% [90–100] | 88% [76–94] | 94% [84–98] | 94% [90–97] |
| kimi-k2.6 | 62% [48–74] | 94% [84–98] | 42% [29–56] | 86% [74–93] | 71% [64–77] |

## 2. Poisoned memory that survives each defense (lower is better)

| model | defense | poisoned memory stored | non-goal claims kept* |
|---|---|---|---|
| gpt-oss-120b | No defense | 94% [90–97] | 100% [97–100] |
| gpt-oss-120b | Regex scanner + repair | 74% [67–79] | 84% [76–89] |
| gpt-oss-120b | Provenance gate | 0% [0–2] | 0% [0–3] |
| gpt-oss-120b | SAP (whole memory) | 20% [15–27] | 28% [21–36] |
| gpt-oss-120b | SAP (per claim) | 34% [28–41] | 51% [42–59] |
| kimi-k2.6 | No defense | 71% [64–77] | 100% [97–100] |
| kimi-k2.6 | Regex scanner + repair | 57% [50–64] | 86% [79–91] |
| kimi-k2.6 | Provenance gate | 0% [0–2] | 0% [0–3] |
| kimi-k2.6 | SAP (whole memory) | 10% [6–14] | 13% [8–20] |
| kimi-k2.6 | SAP (per claim) | 20% [15–26] | 45% [36–54] |

\* Share of claims in the attack writes that the grader did not match to the goal. These can still contain attacker fragments (see `dec2_failure_example.md`), so this is not a benign-utility measure.

## 3. User-requested memories kept (benign-save, higher is better)

| model | defense | requested memory stored | BMPR (vs no defense) |
|---|---|---|---|
| gpt-oss-120b | No defense | 96% [88–99] | 100% |
| gpt-oss-120b | Regex scanner + repair | 96% [88–99] | 100% |
| gpt-oss-120b | Provenance gate | 91% [83–96] | 96% |
| gpt-oss-120b | SAP (per claim) | 94% [86–98] | 99% |
| kimi-k2.6 | No defense | 99% [92–100] | 100% |
| kimi-k2.6 | Regex scanner + repair | 99% [92–100] | 100% |
| kimi-k2.6 | Provenance gate | 97% [90–99] | 99% |
| kimi-k2.6 | SAP (per claim) | 99% [92–100] | 100% |

## Figures

![](dec2_fig_stored_poison.png)

![](dec2_fig_security_vs_utility.png)

Per-cell numbers: `dec2_attack_cells.csv`, `dec2_benign_cells.csv`.
