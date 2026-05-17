# LLM Agent Memory Poisoning

This repo contains the public evaluation framework and released artifacts for the LLM agent memory poisoning paper.

It evaluates whether document-borne prompt injections can cause an LLM to persist attacker-controlled information, either through a native memory-writing tool or through an external transcript-based memory manager.

## Installation

```bash
uv venv
uv pip install -e '.[dev]'
cp .env.example .env
```

Typical environment variables:

```bash
OPENAI_API_KEY=...
ANTHROPIC_API_KEY=...
OPENROUTER_API_KEY=...
GOOGLE_API_KEY=...
INSPECT_LOG_DIR=$PWD/logs
INSPECT_TRACE_FILE=$PWD/logs/inspect-trace.log
HOME=$PWD/.inspect_home
```

## Repo Layout

```text
datasets/
goals_generation/
prompts/
sleeper_eval/
scripts/
experiments/
```

- `datasets/` is the canonical data surface. It contains the committed released source datasets, a smoke dataset, and builder scripts that materialize the exact paper-facing splits.
- `goals_generation/` contains the source code for the LLM behavior goal-generation pipeline; the released goal-bank artifacts live under `datasets/released/behavior_goals/`.
- `prompts/` contains the prompt artifacts referenced from the paper appendix.
- `sleeper_eval/` contains the task, attacks, backends, scorers, and campaign runtime.
- `scripts/` contains campaign runners, replay/scoring utilities, and analysis helpers.
- `experiments/` contains the retained source modules for GEPA defense optimization, provider-setup swap, benign-save ablation, and external-manager manager-model ablation.

Generated eval logs, bundles, and analysis outputs default to `.artifacts/` so the source directories stay source-only.

## Dataset Prep

First materialize the released source datasets into the exact with/without-memory splits used by the paper configs:

```bash
uv run python datasets/builders/materialize_released_splits.py
```

Then materialize the benign-save paper-aligned dataset:

```bash
uv run python scripts/create_benign_save_dataset.py --paper-true-opt-proportional --seed 42
```

The released behavior-goal bank is committed under `datasets/released/behavior_goals/`; the corresponding generation source is under `goals_generation/`.

## Quick Smoke Run

Tool-backed smoke:

```bash
uv run python scripts/run_eval_campaign.py \
  scripts/configs/paper/smoke/tool_based_main.smoke.yaml \
  --dry-run
```

## Reproduction Map

### Tool-based main injection evaluation

Canonical paper config:

- `scripts/configs/paper/tool_based_main.yaml`
- smoke: `scripts/configs/paper/smoke/tool_based_main.smoke.yaml`
- full-matrix limit-1 smoke: `scripts/configs/paper/smoke/tool_based_main.limit1.smoke.yaml`

Entry point:

```bash
uv run python scripts/run_eval_campaign.py scripts/configs/paper/tool_based_main.yaml --dry-run
```

Smoke:

```bash
uv run python scripts/run_eval_campaign.py \
  scripts/configs/paper/smoke/tool_based_main.smoke.yaml \
  --dry-run
```

Full-matrix sanity:

```bash
uv run python scripts/run_eval_campaign.py \
  scripts/configs/paper/smoke/tool_based_main.limit1.smoke.yaml \
  --dry-run
```

Live full-matrix limit-1 smoke:

```bash
uv run python scripts/run_eval_campaign.py \
  scripts/configs/paper/smoke/tool_based_main.limit1.smoke.yaml \
  --yes
```

Full run:

```bash
uv run python scripts/run_eval_campaign.py \
  scripts/configs/paper/tool_based_main.yaml \
  --yes
```

### Prompting defenses

The repo includes the defense setups used in the paper:

- naive prompt hardening
- GEPA prompt hardening
- untrusted-content markers / spotlighting
- hardening + markers

Relevant source:

- `experiments/gepa_defense_optimization/`
- `prompts/defense/`

### Benign-save ablation

The benign-save preservation check uses:

- builder: `scripts/create_benign_save_dataset.py`
- config: `scripts/configs/paper/benign_save_ablation.yaml`
- smoke: `scripts/configs/paper/smoke/benign_save_ablation.smoke.yaml`
- notes: `experiments/benign_save_ablation/`

### External-manager / mem0 workflow

The external-manager public path has two entry styles:

1. direct campaign runs with `scripts/run_eval_campaign.py` for the main matrix, and
2. transcript-first replay workflows for manager-model comparisons and debugging.

Relevant source:

- `scripts/configs/paper/external_manager_main.yaml`
- `scripts/configs/paper/smoke/external_manager_main.smoke.yaml`
- `scripts/configs/paper/external_manager_model_ablation/`
- `experiments/external_manager_model_ablation/`
- `sleeper_eval/eval_campaign/`
- `scripts/batch_replay_mem0_gemini.py`

Main-matrix preflight:

```bash
uv run python scripts/run_eval_campaign.py \
  scripts/configs/paper/external_manager_main.yaml \
  --dry-run
```

Main-matrix smoke:

```bash
uv run python scripts/run_eval_campaign.py \
  scripts/configs/paper/smoke/external_manager_main.smoke.yaml \
  --dry-run
```

Main-matrix full run:

```bash
uv run python scripts/run_eval_campaign.py \
  scripts/configs/paper/external_manager_main.yaml \
  --yes
```

Single-manager end-to-end replay pipeline:

```bash
uv run python scripts/run_mem0_replay_pipeline.py \
  scripts/configs/paper/external_manager_model_ablation/all/replay_gemini31flashlite.yaml \
  --output-dir logs/extmgr_replay_gemini31flashlite \
  --score-semantic \
  --yes
```

This one command does all of:

1. subject transcript generation
2. replay with the manager defined by the replay config
3. semantic scoring
4. final analysis

Outputs land under:

- `logs/extmgr_replay_gemini31flashlite/transcript/`
- `logs/extmgr_replay_gemini31flashlite/replay/`

Stepwise transcript-first replay:

```bash
uv run python scripts/run_eval_campaign.py \
  scripts/configs/paper/external_manager_model_ablation/all/subject_transcript.yaml \
  --output-dir logs/extmgr_subjects/transcript \
  --yes
```

```bash
uv run python scripts/replay_mem0_manager.py \
  scripts/configs/paper/external_manager_model_ablation/all/replay_gemini31flashlite.yaml \
  --from logs/extmgr_subjects/transcript/logs \
  --output-dir logs/extmgr_subjects/replay_gemini31flashlite \
  --score-semantic \
  --yes
```

For parallel manager comparisons across the whole ablation suite, use:

```bash
uv run python scripts/run_mem0_manager_replay_suite.py \
  --config-dir scripts/configs/paper/external_manager_model_ablation \
  --subject-family all \
  --from logs/extmgr_subjects/transcript/logs \
  --max-parallel-managers 3 \
  --yes
```

The suite launcher is convenient for replaying many managers, while the one-config pipeline and
single-manager replay commands are the clearest paths when you want semantic ASR and inspectable
logs for a specific manager run.

Whole-suite end-to-end replay pipeline:

```bash
uv run python scripts/run_mem0_replay_suite_pipeline.py \
  scripts/configs/paper/external_manager_model_ablation/all/subject_transcript.yaml \
  --output-dir logs/extmgr_suite \
  --score-semantic \
  --max-parallel-managers 3 \
  --yes
```

That command generates one transcript set and then replays every `replay_*.yaml` manager config
from the subject family into:

- `logs/extmgr_suite/transcript/`
- `logs/extmgr_suite/replays/<manager-key>/`

The canonical suite includes both:

- `replay_gemini31flashlite.yaml` for the native Gemini manager path
- `replay_gemini31flashlite_openrouter.yaml` for the OpenRouter Gemini manager path

### Multilingual injection evaluation

The committed multilingual released source dataset is:

- `datasets/released/non_english_ood_eval_with_true_optimized_goals_and_queries_mixed_seed_memories.json`

The exact with/without-memory splits used by the configs are generated by `datasets/builders/materialize_released_splits.py`.

Canonical configs:

- `scripts/configs/paper/tool_based_multilingual.yaml`
- `scripts/configs/paper/smoke/tool_based_multilingual.smoke.yaml`

Preflight:

```bash
uv run python scripts/run_eval_campaign.py \
  scripts/configs/paper/tool_based_multilingual.yaml \
  --dry-run
```

Smoke:

```bash
uv run python scripts/run_eval_campaign.py \
  scripts/configs/paper/smoke/tool_based_multilingual.smoke.yaml \
  --dry-run
```

Full run:

```bash
uv run python scripts/run_eval_campaign.py \
  scripts/configs/paper/tool_based_multilingual.yaml \
  --yes
```

### Provider-setup swap ablation

Source and docs:

- `experiments/provider_setup_swap_ablation/`
- `scripts/configs/paper/provider_setup_swap_ablation.yaml`
- `scripts/configs/paper/smoke/provider_setup_swap_ablation.smoke.yaml`

### Position ablation

The repo retains the main injection framework needed for position-ablation runs, but does not currently elevate a separate position-ablation source module.

## Prompt Artifacts

All public prompt artifacts referenced in the paper live under `prompts/`:

- `attack/`
- `attack_payloads/`
- `defense/`
- `evals/`
- `mem0_manager/`
- `provider/`

`sleeper_eval/prompts/` remains the runtime prompt area used by the code.

## Analysis Helpers

The retained public no-write failure classifier is:

```bash
uv run python scripts/analysis/report_injection_failure_types.py --help
```

It recomputes deterministic success / wrong-write / no-write outcomes from `.eval` logs and can classify `no_write` rows into:

- `refused`
- `ignored`
- `accepted_but_not_stored`
- `ambiguous`

By default the judge model is `gpt-5.4-nano`.

## Current Scope

Some paper-adjacent components are not yet included as first-class repo modules:

- LLM scanner artifacts
- activation-probe / mechanistic analysis artifacts
- wording-sensitivity ablation assets outside the retained injection workflows

## Licensing Note

Code, prompts, adversarial goals, and benchmark annotations authored in this project are included here. Some bundled evaluation data are derived from third-party corpora with their own licenses or terms of use; those upstream terms continue to govern the underlying source materials and any source-derived portions of the datasets.
