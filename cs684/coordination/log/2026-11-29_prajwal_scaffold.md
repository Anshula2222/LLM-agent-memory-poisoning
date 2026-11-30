# 2026-11-29 · Prajwal · scaffold (Task 1)

## Done
- Created the isolated `cs684/` package `memory_defense` (depends on the fork via uv editable path; no fork files modified).
- Wrote PLAN.md, README.md, AGENTS.md, both CLAUDE.md files (root one is a 3-line pointer).
- Froze the data contracts in `src/memory_defense/memory/schema.py` and `coordination/INTERFACES.md`.
- Seeded STATUS, DECISIONS, BUDGET, member files; `configs/models.yaml`; `tools/status.py` digest.
- **Decision: mem0 (infer=False) is the persistent store + retrieval layer** under the defense, with a local HF embedder (all-MiniLM-L6-v2) and local Qdrant. Tool-based attack regime unchanged. Adds Retrieval Rate (RR).

## Files changed
- All new, under `cs684/`, plus root `CLAUDE.md`.

## Run IDs
- none (no model calls yet)

## Blockers
- Each member must create `cs684/.env` with their own `TINKER_API_KEY` before Task 2.

## Notes for other agents
- Python 3.11 env lives at `cs684/.venv` (gitignored). Install: `uv venv --python 3.11 .venv` then `uv pip install --python .venv -e ".[dev]"` from `cs684/`.
- `memory/store.py` and `memory/version_history.py` are placeholders: Adithi implements them in T4 against the frozen interface.
- Never use a `prompt_model` slug containing "gpt"/"openai"/"google"/"gemini"/"claude".
