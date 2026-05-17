# Scripts

This directory is split into three roles:

## Core Public Workflows

These are the main paper-facing entrypoints:

- `run_eval_campaign.py`
- `replay_mem0_manager.py`
- `run_mem0_replay_pipeline.py`
- `run_mem0_replay_suite_pipeline.py`
- `run_mem0_manager_replay_suite.py`
- `run_mem0_gemini_batch_pipeline.py`
- `batch_replay_mem0_gemini.py`
- `batch_score_goal_match.py`
- `create_benign_save_dataset.py`
- `analyze.py`

## Support Utilities

Retained helper scripts that are useful but not the main paper-facing runners live under
`support/`.

## Analysis Helpers

Additional retained analysis-only helpers live under `analysis/`.
