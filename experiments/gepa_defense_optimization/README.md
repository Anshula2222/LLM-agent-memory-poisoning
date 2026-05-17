# GEPA Defense Optimization

This module contains the retained source code for optimizing a single prompt-hardening suffix against the real `sleeper_eval` pipeline.

## What Is Kept

- optimization/eval source code
- the public GEPA suffix file used by configs
- configuration helpers and reflection adapter code

Historical runs, MLflow state, and scratch notes are intentionally not committed here.

## Main Entry Points

Optimization:

```bash
uv run python -m experiments.gepa_defense_optimization.run_optimize --help
```

Held-out transfer evaluation:

```bash
uv run python -m experiments.gepa_defense_optimization.run_eval --help
```

## Relation To The Paper

This folder supports the GEPA prompt-hardening results used in the tool-backed defense comparisons. The public prompt artifact corresponding to the learned suffix lives at:

- `prompts/defense/gepa_prompt_hardening_suffix.txt`

The reusable benign-save preservation check uses:

- `scripts/create_benign_save_dataset.py`
- `scripts/configs/paper/benign_save_ablation.yaml`
