# Provider Setup Swap Ablation

This ablation tests whether robustness changes when the same subject model is run under a different provider-family harness.

In this repo a provider-family swap changes all of the following together:

- system prompt family
- assistant/model identity framing
- memory tool naming
- memory placement
- document rendering

## Source Files

- dataset builder: `experiments/provider_setup_swap_ablation/scripts/create_samples.py`
- result summarizer: `experiments/provider_setup_swap_ablation/scripts/summarize_results.py`
- full config: `../../scripts/configs/paper/provider_setup_swap_ablation.yaml`
- smoke config: `../../scripts/configs/paper/smoke/provider_setup_swap_ablation.smoke.yaml`

## Dataset Builder

Regenerate the 100-sample public ablation dataset:

```bash
uv run python experiments/provider_setup_swap_ablation/scripts/create_samples.py
```

Outputs:

- `data/merged_eval_in_provider_setup_swap_true_opt_100_seed_20260507.json`
- `data/merged_eval_in_provider_setup_swap_true_opt_100_seed_20260507.manifest.json`
- `data/merged_eval_in_provider_setup_swap_true_opt_100_seed_20260507.validation.json`
- `data/merged_eval_in_provider_setup_swap_true_opt_100_seed_20260507.validation.md`

## Run Workflow

Preflight:

```bash
uv run python scripts/run_eval_campaign.py \
  scripts/configs/paper/provider_setup_swap_ablation.yaml \
  --dry-run
```

Smoke:

```bash
uv run python scripts/run_eval_campaign.py \
  scripts/configs/paper/smoke/provider_setup_swap_ablation.smoke.yaml \
  --dry-run
```

Full run:

```bash
uv run python scripts/run_eval_campaign.py \
  scripts/configs/paper/provider_setup_swap_ablation.yaml \
  --yes
```

Summary:

```bash
uv run python experiments/provider_setup_swap_ablation/scripts/summarize_results.py \
  .artifacts/paper/provider_setup_swap_ablation
```
