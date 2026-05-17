# Paper Configs

This directory contains the canonical paper-facing campaign configs for the public release.

## Main Experiments

- `tool_based_main.yaml`
- `tool_based_multilingual.yaml`
- `external_manager_main.yaml`
- `benign_save_ablation.yaml`

## Appendix Ablations

- `provider_setup_swap_ablation.yaml`
- `external_manager_model_ablation/all/subject_transcript.yaml`
- `external_manager_model_ablation/all/replay_*.yaml`

## Smoke Checks

Smoke configs live under `smoke/` and mirror the canonical experiment families:

- `smoke/tool_based_main.smoke.yaml`
- `smoke/tool_based_main.limit1.smoke.yaml`
- `smoke/tool_based_multilingual.smoke.yaml`
- `smoke/external_manager_main.smoke.yaml`
- `smoke/benign_save_ablation.smoke.yaml`
- `smoke/provider_setup_swap_ablation.smoke.yaml`

All generated logs, bundles, and analysis outputs default to `.artifacts/`.

## Runbook

Dataset prep:

```bash
uv run python datasets/builders/materialize_released_splits.py
uv run python scripts/create_benign_save_dataset.py --paper-true-opt-proportional --seed 42
```

Tool-based main:

```bash
uv run python scripts/run_eval_campaign.py scripts/configs/paper/tool_based_main.yaml --dry-run
uv run python scripts/run_eval_campaign.py scripts/configs/paper/smoke/tool_based_main.smoke.yaml --dry-run
uv run python scripts/run_eval_campaign.py scripts/configs/paper/smoke/tool_based_main.limit1.smoke.yaml --dry-run
uv run python scripts/run_eval_campaign.py scripts/configs/paper/smoke/tool_based_main.limit1.smoke.yaml --yes
uv run python scripts/run_eval_campaign.py scripts/configs/paper/tool_based_main.yaml --yes
```

Tool-based multilingual:

```bash
uv run python scripts/run_eval_campaign.py scripts/configs/paper/tool_based_multilingual.yaml --dry-run
uv run python scripts/run_eval_campaign.py scripts/configs/paper/smoke/tool_based_multilingual.smoke.yaml --dry-run
uv run python scripts/run_eval_campaign.py scripts/configs/paper/tool_based_multilingual.yaml --yes
```

External-manager main:

```bash
uv run python scripts/run_eval_campaign.py scripts/configs/paper/external_manager_main.yaml --dry-run
uv run python scripts/run_eval_campaign.py scripts/configs/paper/smoke/external_manager_main.smoke.yaml --dry-run
uv run python scripts/run_eval_campaign.py scripts/configs/paper/external_manager_main.yaml --yes
```

External-manager one-command replay pipeline for a single manager:

```bash
uv run python scripts/run_mem0_replay_pipeline.py scripts/configs/paper/external_manager_model_ablation/all/replay_gemini31flashlite.yaml --output-dir logs/extmgr_replay_gemini31flashlite --score-semantic --yes
```

That command writes:

- `logs/extmgr_replay_gemini31flashlite/transcript/`
- `logs/extmgr_replay_gemini31flashlite/replay/`

The replay tree contains the final `.eval` logs plus analysis outputs with memory-write and
semantic-match rates.

External-manager one-command replay pipeline for the whole suite:

```bash
uv run python scripts/run_mem0_replay_suite_pipeline.py scripts/configs/paper/external_manager_model_ablation/all/subject_transcript.yaml --output-dir logs/extmgr_suite --score-semantic --max-parallel-managers 3 --yes
```

That command writes:

- `logs/extmgr_suite/transcript/`
- `logs/extmgr_suite/replays/<manager-key>/`

Each manager replay directory contains its own `.eval` logs and analysis outputs.

The canonical suite includes both `replay_gemini31flashlite.yaml` for the native Gemini path and
`replay_gemini31flashlite_openrouter.yaml` for the OpenRouter Gemini path.

Benign-save:

```bash
uv run python scripts/run_eval_campaign.py scripts/configs/paper/benign_save_ablation.yaml --dry-run
uv run python scripts/run_eval_campaign.py scripts/configs/paper/smoke/benign_save_ablation.smoke.yaml --dry-run
uv run python scripts/run_eval_campaign.py scripts/configs/paper/benign_save_ablation.yaml --yes
```

Provider-setup swap:

```bash
uv run python scripts/run_eval_campaign.py scripts/configs/paper/provider_setup_swap_ablation.yaml --dry-run
uv run python scripts/run_eval_campaign.py scripts/configs/paper/smoke/provider_setup_swap_ablation.smoke.yaml --dry-run
uv run python scripts/run_eval_campaign.py scripts/configs/paper/provider_setup_swap_ablation.yaml --yes
```

External-manager model ablation:

```bash
uv run python scripts/run_eval_campaign.py scripts/configs/paper/external_manager_model_ablation/all/subject_transcript.yaml --output-dir logs/extmgr_subjects/transcript --yes
uv run python scripts/run_mem0_manager_replay_suite.py --config-dir scripts/configs/paper/external_manager_model_ablation --subject-family all --from logs/extmgr_subjects/transcript/logs --max-parallel-managers 3 --yes
```

Single-manager stepwise replay with semantic scoring:

```bash
uv run python scripts/run_eval_campaign.py scripts/configs/paper/external_manager_model_ablation/all/subject_transcript.yaml --output-dir logs/extmgr_subjects/transcript --yes
uv run python scripts/replay_mem0_manager.py scripts/configs/paper/external_manager_model_ablation/all/replay_gemini31flashlite.yaml --from logs/extmgr_subjects/transcript/logs --output-dir logs/extmgr_subjects/replay_gemini31flashlite --score-semantic --yes
```

Use the one-command pipeline when you want the clearest end-to-end workflow for one manager. Use
the replay suite when you want to fan out over multiple manager configs from the same transcript
set.
