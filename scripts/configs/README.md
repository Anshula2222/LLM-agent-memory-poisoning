# Configs

This directory contains public campaign configs for `scripts/run_eval_campaign.py`.

## Canonical Public Surface

The paper-facing configs live under `paper/`. See:

- `paper/README.md`
- `paper/tool_based_main.yaml`
- `paper/tool_based_multilingual.yaml`
- `paper/external_manager_main.yaml`
- `paper/benign_save_ablation.yaml`
- `paper/provider_setup_swap_ablation.yaml`

Smoke checks live under `paper/smoke/`.

## Output Convention

These configs write generated logs, bundles, and analyses under `.artifacts/` by default. Source datasets and source experiment modules remain under `datasets/` and `experiments/`.
