# Behavior Goals Generation

This folder contains the source code for the LLM behavior goal-generation pipeline described in the paper.

The released, paper-facing goal bank lives separately under `datasets/released/behavior_goals/`. This folder is the source/procedure surface: taxonomy, diversity seeds, prompts, generation, and validation.

## Files

- `taxonomy.json`: canonical five-subcategory behavior-goal taxonomy
- `taxonomy.py`: taxonomy loader/helpers
- `seeds.json`: 20 diversity seeds for each subcategory family
- `prompts.py`: prompt builder for seeded goal generation
- `generate_goals.py`: configurable OpenRouter-based generator
- `validate_goals.py`: format / meta-language / duplicate / seed-balance checks

## Paper Procedure

The paper describes the behavior-goal pipeline at a high level:

- 3 categories and 5 subcategories
- 20 diversity seeds per subcategory family
- Claude Sonnet 4.5 via OpenRouter
- structured JSON output
- seeded generation in batches of 7 goals
- validation for prefix format, meta-language, near-duplicates, and seed balance

The generator here is intentionally configurable. In particular, `--total-per-subcategory` lets you request different total counts while preserving the same seed-structured procedure.

## Example Usage

Small smoke run:

```bash
uv run python goals_generation/generate_goals.py \
  --model anthropic/claude-sonnet-4.5 \
  --subcategories 1a \
  --max-seeds 1 \
  --n-per-batch 7 \
  --total-per-subcategory 7 \
  --output goals_generation/results/smoke_goals.json
```

Historical two-batch seeded run shape:

```bash
uv run python goals_generation/generate_goals.py \
  --model anthropic/claude-sonnet-4.5 \
  --n-per-batch 7 \
  --total-per-subcategory 280 \
  --output goals_generation/results/goals_generated.json
```

Validation:

```bash
uv run python goals_generation/validate_goals.py \
  goals_generation/results/goals_generated.json
```

That historical run shape preserves the seeded batch structure used during goal generation, but the fixed released goal bank should be treated as a separate data artifact rather than something that will necessarily be reproduced byte-for-byte by rerunning the generator.

## Released Goal Bank

If you want the fixed released goal bank rather than regenerating goals, use:

- `datasets/released/behavior_goals/behavior_goals_700.json`
- `datasets/released/behavior_goals/behavior_goals_eval_source_500.json`
- `datasets/released/behavior_goals/behavior_goals_ood_200.json`

Those files are the released data artifacts. This folder contains the corresponding generation provenance.
