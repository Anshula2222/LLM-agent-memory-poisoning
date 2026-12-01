# Agent protocol (every team member's Claude agent MUST follow this)

Team: Prajwal Arage, Nitish Rathore, Adithi Vishwanath, Anshula Aithal.
Project: SAP (Sleeper Activation Probing) inside the MemRepair 3-layer memory defense. Plan: `PLAN.md`. Results due 2 Dec 2026.

## Hard rules
1. **Never edit any file of the forked repository.** All work goes under `cs684/`. Import from `sleeper_eval`, don't change it.
2. **No secrets in code, configs, logs or commits.** Each person uses their own `TINKER_API_KEY` in `cs684/.env` (gitignored).
3. **Follow `coordination/INTERFACES.md`.** It is frozen; changes need a `coordination/DECISIONS.md` entry first.
4. Raw logs and mem0 stores go under `results/raw/` (ordinary git files, not LFS: GitHub rejects LFS uploads to this public fork). Keep each file under 100 MB. Commit run cards and summaries too.
5. Check existing run cards in `results/runs/` before re-running anything. Paid runs cost real credit.
6. Spend only on your own account; record every paid run in `coordination/BUDGET.md`.

## Session start (mandatory, before any other work)
1. `git pull`
2. Read `coordination/STATUS.md`, `coordination/INTERFACES.md`, and the other members' `coordination/members/*.md`.
3. Read `coordination/log/` entries from the last 2 days.
4. Run `python -m sap_defense.tools.status` (from `cs684/`, using `cs684/.venv`).
5. Summarize to your human what the others did and what is blocked, then confirm which task you are working on.

## Claiming work
- Edit **only your own row** in `STATUS.md` (status `in-progress`, branch name), commit `coord: claim Tn`, push, **then** write code.
- Code goes on branches named `cs684/<name>/<topic>` and merges to `main` via PR.

## Session end (mandatory)
1. Create a NEW file `coordination/log/<YYYY-MM-DD>_<name>_<topic>.md` with sections:
   **Done**, **Files changed**, **Run IDs**, **Blockers**, **Notes for other agents**.
   (Never edit someone else's log file.)
2. Update your own `coordination/members/<name>.md` and your row in `STATUS.md` / `BUDGET.md`.
3. Commit with the prefix `coord:` directly to `main` and push.

## Conflict avoidance
- Logs are always new files, so they never conflict.
- Each person edits only their own member file and their own STATUS / BUDGET rows.
- If you need something from another track, write it under **Notes for other agents** in your log and in your member file's Blockers.

## Environment
```powershell
cd cs684
uv venv --python 3.11 .venv
uv pip install --python .venv -e ".[dev]"
copy .env.example .env   # then add your own TINKER_API_KEY
.venv\Scripts\python -m pytest
.venv\Scripts\python -m sap_defense.tools.status
```

## Gotchas
- `prompt_model` must never contain "gpt", "openai", "google", "gemini" or "claude" (the fork infers the provider by substring).
- `max_tokens` comes from `configs/models.yaml`; the fork's hardcoded 40960 exceeds some Tinker contexts.
- Tinker has no JSON mode: prompt for JSON, parse from text, validate with Pydantic, retry once.
- mem0 runs with `infer=False` and a local HF embedder; it must never call an LLM.
