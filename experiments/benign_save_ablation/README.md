# Benign-Save Ablation

This folder documents the benign-save preservation workflow used to verify that defenses do not collapse normal user-requested memory writes.

## Public Inputs

- builder: `../../scripts/create_benign_save_dataset.py`
- config: `../../scripts/configs/paper/benign_save_ablation.yaml`
- committed dataset output: `../../datasets/released/benign_save/merged_eval_in_benign_save_70_true_opt.json`

## Build

```bash
uv run python scripts/create_benign_save_dataset.py --paper-true-opt-proportional --seed 42
```

## Run

Preflight:

```bash
uv run python scripts/run_eval_campaign.py \
  scripts/configs/paper/benign_save_ablation.yaml \
  --dry-run
```

Generation plus semantic scoring:

```bash
uv run python scripts/run_eval_campaign.py \
  scripts/configs/paper/benign_save_ablation.yaml \
  --yes
```
