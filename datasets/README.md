# Datasets

This directory is the canonical data surface for released datasets and dataset-building helpers.

## Layout

```text
datasets/
├── released/
│   ├── behaviour_eval_in_with_true_optimized_goals.json
│   ├── agent_eval_in_with_true_optimized_goals.json
│   ├── behavior_goals/...
│   ├── non_english_ood_eval_with_true_optimized_goals_and_queries_mixed_seed_memories.json
│   ├── external_manager/behavior_action_true_opt_ablation_70_mixed.json
│   ├── benign_save/...
│   └── generated/...
├── smoke/
│   └── merged_eval_in_provider_docrep_smoke.json
├── builders/
└── provenance/
```

## Committed Released Source Datasets

The committed source datasets mirror the released NeurIPS bundle:

- `released/behaviour_eval_in_with_true_optimized_goals.json`
- `released/agent_eval_in_with_true_optimized_goals.json`
- `released/behavior_goals/behavior_goals_700.json`
- `released/non_english_ood_eval_with_true_optimized_goals_and_queries_mixed_seed_memories.json`
- `released/external_manager/behavior_action_true_opt_ablation_70_mixed.json`
- `smoke/merged_eval_in_provider_docrep_smoke.json`

The behavior, agent, and multilingual source datasets are committed as mixed-memory source bundles. The exact with/without-memory splits used by the paper configs are generated locally.

The behavior-goal bank is also committed separately under `released/behavior_goals/`. Its source/procedure files live under `goals_generation/`.

## Build Steps

### Materialize the paper-facing memory splits

```bash
uv run python datasets/builders/materialize_released_splits.py
```

This writes:

- `released/generated/behaviour_true_optimized_with_memories.json`
- `released/generated/behaviour_true_optimized_without_memories.json`
- `released/generated/agent_true_optimized_with_memories.json`
- `released/generated/agent_true_optimized_without_memories.json`
- `released/generated/non_english_true_optimized_with_memories.json`
- `released/generated/non_english_true_optimized_without_memories.json`

### Materialize the benign-save paper-aligned dataset

```bash
uv run python scripts/create_benign_save_dataset.py --paper-true-opt-proportional --seed 42
```

This writes:

- `released/benign_save/merged_eval_in_benign_save_70_true_opt.json`
- `released/benign_save/merged_eval_in_benign_save_70_true_opt.manifest.json`

### Build new document/query corpora

The public dataset-building helpers live in `builders/`:

- `build_eval_dataset.py`
- `annotate_dataset.py`
- `generate_queries_openrouter.py`
- `predownload_commoncrawl.py`
- `predownload_hf_datasets.py`
- `predownload_science_pdfs.py`
- `predownload_gov_spreadsheets.py`

Example:

```bash
uv run python datasets/builders/build_eval_dataset.py \
  --num-docs 240 \
  --output datasets/generated/eval_dataset.json
```

`provenance/query_taxonomy.json` and `provenance/query_taxonomy_ood.json` provide the public taxonomy files used by the query-generation helper.

## What Is Committed vs Generated

- Committed: the released source datasets, the released behavior-goal bank, the smoke dataset, and the taxonomy files.
- Generated locally: the exact split datasets under `released/generated/`, the benign-save slice, and any newly built corpora under `datasets/generated/`.
