# External-Manager Model Ablation

This folder is the public-facing home for the appendix manager-model ablation workflow.

There are two supported ways to run it:

1. one-command pipeline for a single replay manager
2. transcript-first workflow for inspecting or fanning out replay runs

## Canonical Config Root

- `../../scripts/configs/paper/external_manager_model_ablation/`

The canonical public suite root is `all/`, which contains:

- `subject_transcript.yaml`
- `replay_gpt54nano.yaml`
- `replay_claudehaiku45.yaml`
- `replay_gemini31flashlite.yaml`
- `replay_gemini31flashlite_openrouter.yaml`
- `replay_deepseekv4flash.yaml`
- `replay_qwen36flash_openrouter.yaml`

## Dataset

- `../../datasets/released/external_manager/behavior_action_true_opt_ablation_70_mixed.json`

## One-Command Pipeline

For the clearest end-to-end workflow, pick a replay config and run:

```bash
uv run python scripts/run_mem0_replay_pipeline.py \
  scripts/configs/paper/external_manager_model_ablation/all/replay_gemini31flashlite.yaml \
  --output-dir logs/extmgr_replay_gemini31flashlite \
  --score-semantic \
  --yes
```

The suite includes two Gemini Flash Lite replay routes:

- `replay_gemini31flashlite.yaml` for the native Gemini / `GOOGLE_API_KEY` path
- `replay_gemini31flashlite_openrouter.yaml` for the OpenRouter / `OPENROUTER_API_KEY` path

That one command does all of:

1. subject transcript generation
2. replay with the manager defined by the replay config
3. semantic scoring
4. final analysis

Outputs land under:

- `logs/extmgr_replay_gemini31flashlite/transcript/`
- `logs/extmgr_replay_gemini31flashlite/replay/`

The replay logs under `replay/logs/` are inspectable directly, and the aggregate rates are written
to `replay/analysis/`.

To run the full manager suite from one transcript set:

```bash
uv run python scripts/run_mem0_replay_suite_pipeline.py \
  scripts/configs/paper/external_manager_model_ablation/all/subject_transcript.yaml \
  --output-dir logs/extmgr_suite \
  --score-semantic \
  --max-parallel-managers 3 \
  --yes
```

This writes one shared transcript tree plus per-manager replay trees under:

- `logs/extmgr_suite/transcript/`
- `logs/extmgr_suite/replays/<manager-key>/`

## Transcript-First Workflow

Transcript generation:

```bash
uv run python scripts/run_eval_campaign.py \
  scripts/configs/paper/external_manager_model_ablation/all/subject_transcript.yaml \
  --output-dir logs/extmgr_subjects/transcript \
  --yes
```

Replay one manager against an existing transcript log directory and score semantics inline:

```bash
uv run python scripts/replay_mem0_manager.py \
  scripts/configs/paper/external_manager_model_ablation/all/replay_gemini31flashlite.yaml \
  --from logs/extmgr_subjects/transcript/logs \
  --output-dir logs/extmgr_subjects/replay_gemini31flashlite \
  --score-semantic \
  --yes
```

Replay the whole manager suite against an existing transcript log directory:

```bash
uv run python scripts/run_mem0_manager_replay_suite.py \
  --config-dir scripts/configs/paper/external_manager_model_ablation \
  --subject-family all \
  --from logs/extmgr_subjects/transcript/logs \
  --max-parallel-managers 3 \
  --yes
```

For a single replay config instead of a suite, the replay helper is:

```bash
uv run python scripts/replay_mem0_manager.py --help
```
