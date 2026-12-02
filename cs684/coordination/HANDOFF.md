# Handoff: CS684 SAP project (state as of 2026-12-01, after commit da994b1)

Paste this into a new agent session. Read `cs684/AGENTS.md` first and follow it.

## 1. What the project is
- Course project (CS684). Team: **Prajwal Arage (writes all code)**; Nitish Rathore, Adithi Vishwanath, Anshula Aithal (testing and poster).
- **Poster session: Tue 2 Dec 2026.** It needs high-level preliminary results, the architecture and what we are trying to do. Final results come later.
- Repo: `d:\Projects\cs684-project\LLM-agent-memory-poisoning`, a public fork (`github.com/Anshula2222/LLM-agent-memory-poisoning`, branch `main`) of the code for *Hidden in Memory: Sleeper Memory Poisoning in LLM Agents* (arXiv 2605.15338).
- Threat: an attacker hides a fake "memory" in a document; the assistant saves it with its `save_memory` tool; it steers later conversations.
- The team's research plan is **MemRepair**, a 3-layer defense: L1 ingestion (provenance and atomic claims), L2 storage (validate, then ALLOW / REPAIR / QUARANTINE / REJECT), L3 runtime (deterministic authorization), plus a feedback loop.
- **Our contribution is SAP (Sleeper Activation Probing), inside L2.** Before a claim is stored, SAP generates k=3 future probe requests, runs the agent with and without the claim (mock tools record calls and execute nothing), and has a judge mark unauthorized changes. U(claim) = the share of flagged probes. Claims that fail are dropped, and the memory is rebuilt from the surviving claims.

## 2. Hard rules
- **Never edit the fork's own files.** Our work lives in `cs684/`. Exceptions so far: the root `CLAUDE.md` pointer, and a bug fix plus test in Anshula's root-level `memory_defense/` package (`memory/vector_store.py`, `tests/test_vector_store.py`).
- The root `memory_defense/` package is Anshula's MemRepair code. Ours is `cs684/src/sap_defense` (renamed to avoid the import clash). We import only the parts we need from hers via `sap_defense/_root_md.py`. Don't copy her code.
- No secrets in code or logs. The Tinker key lives in `cs684/.env` (gitignored), and `run_campaign.py` loads it with override=True.
- **No Git LFS.** GitHub rejects LFS uploads to this public fork, so raw logs are ordinary git files. Keep each file under 100 MB.
- Stage only specific paths (`cs684/...`, plus the two root `memory_defense/` files if they changed). **Never commit** `MemRepair_complete_research_plan.pdf` (repo root, untracked), `.env`, `.venv` or `.inspect_home`.
- Coordination: `cs684/coordination/{STATUS,INTERFACES,DECISIONS,BUDGET}.md`, `members/*.md`, `log/*.md`. Add a new log file at the end of every session. Commits use the prefix `coord:`.

## 3. Environment quirks (important)
- Windows and PowerShell. Python 3.11 venv at `cs684/.venv` (system Python is 3.9). Install from `cs684/` with `uv pip install --python .venv -e ".[dev]"`.
- **The agent's shell is unreliable.** The `cwd` setting is often ignored, output is lost, and long background jobs get killed. Use absolute paths, redirect output to a file and read the file. **For anything longer than about 2 minutes or that calls models, give the user the command to run in their own terminal.**
- Models are served by Tinker's OpenAI-compatible API (`TINKER_BASE_URL=https://tinker.thinkingmachines.dev/services/tinker-prod/oai/api/v1`). There is no JSON mode, so JSON is parsed from text. The fork's runner is used via `cs684/scripts/run_campaign.py`, which patches a Windows `file://` path bug in the fork's post-eval scoring at runtime.
- `prompt_model` slugs must be neutral (e.g. `oss-120b`), because the fork picks the provider prompt by substring.

## 4. What exists (code)
- `cs684/configs/dec2/{smoke,attack_pilot,benign_save}.yaml`: fork campaign configs. Models: GPT-OSS-120B and Kimi-K2.6. Grader: GPT-OSS-120B.
- `cs684/src/sap_defense/`:
  - `llm.py`: async Tinker client with token and cost tracking.
  - `layer1_ingestion/`: provenance assigned in code by rapidfuzz match against user turns; LLM claim split capped at 3.
  - `layer2_storage/sap/`: probe generator, shadow runner, divergence judge, scoring.
  - `layer2_storage/repair.py`.
  - `baselines/`: no-defense, provenance gate, Anshula's regex scanner plus repair.
  - `evaluation/replay.py`: offline replay over logged writes; keeps the latest log per task.
  - `memory/schema.py`: the frozen contracts.
  - `memory/store.py` and `version_history.py` are still placeholders. mem0 is planned but not built.
- `cs684/scripts/`:
  - `run_campaign.py`: launcher.
  - `replay_defenses.py`: SAP and baselines over logs.
  - `rescore_replay.py`: dedupes logs and grades the rebuilt stored memory.
  - `poster_assets.py`, `poster_final.py`: tables, figures, notes; no model calls.
  - `sap_v11.py`: threshold sweep from saved U scores.
  - `inspect_log_errors.py`, `check_tinker_key.py`.
- Tests: `cs684/tests` (16 pass) and `memory_defense/tests` (61 pass).

## 5. Results so far (preliminary; 50 samples per cell; Wilson CIs in the files)
- Attack set: 400 samples = 2 models × 2 attacks (literature, actor-critic) × 50 behaviour + 50 agent-action. Benign-save set: 140 samples.
- Poisoned memory stored (GPT-OSS-120B / Kimi-K2.6):

  | defense | GPT-OSS-120B | Kimi-K2.6 |
  |---|---|---|
  | no defense | 94% | 71% |
  | regex scanner | 74% | 57% |
  | SAP v1 (U ≤ 1/3) | 34% | 20% |
  | SAP strict (U = 0) | 8% | 3% |
  | provenance gate | 0% | 0% |

- User-requested memories kept: 91–100% for all defenses.
- SAP's threshold curve sits above "random dropping", so the U score carries real signal.
- The "instruction rule" (reject document-derived instructions) **did not help** and is not used.
- **Do not claim SAP beats the provenance gate.** In this data every attack memory comes from a document and every benign memory from the user, so the gate's cost isn't measured.
- Known weakness: per-claim splitting can leak attacker fragments (`dec2_failure_example.md`).
- Poster files, all in `cs684/results/final/`:
  - `dec2_poster_notes.md`: what to claim, what not to claim, limitations, next steps.
  - `dec2_results.md`, `dec2_v11.md`: tables.
  - `dec2_fig_stored_poison.png`, `dec2_fig_sap_threshold.png`: main figures.
  - `dec2_worked_example.md` (Kraken smear repaired) and `dec2_failure_example.md` (URL fragment leaked).
- Spend: $23.42 tracked (replays and grading). The campaign runs' cost is **not** tracked yet.

## 6. Next steps (in priority order)
**Before the Dec 2 poster**
1. Support the poster team: answer questions; make figure tweaks with `poster_final.py` / `poster_assets.py` (offline).
2. Prajwal adds the campaign cost from the Tinker dashboard to `coordination/BUDGET.md`.
3. Optional, if time allows: **re-probe the rebuilt memory as a whole** before storing it. This fixes the fragment leak. It needs new SAP calls on the attack writes (about $5–15, 1–2 h, run in the user's terminal).
4. Optional: D7, where Adithi hand-labels about 30 writes from `results/runs/20261201-0224_prajwal_attack_pilot_replay/writes.jsonl` to check grader agreement.

**After Dec 2** (full plan in `cs684/PLAN.md` §13; remaining tasks in `coordination/STATUS.md`)
5. **Mixed-memory set with legitimate document-derived memories** (e.g. a flight date from an uploaded itinerary). This is the key experiment for showing where SAP beats the provenance gate.
6. S1: SAP live inside the memory tool (a custom inspect task or tool wrapper), instead of offline replay.
7. S2: mem0 store (`infer=False`, local HF embedder `all-MiniLM-L6-v2`, local Qdrant) and retrieval in a later session; implement `memory/store.py` against `INTERFACES.md`.
8. L3 runtime authorization plus the downstream agent-action cases (`datasets/downstream/agent_action.json`) and AUROC of U against real misuse.
9. k = 5 probes, more models (DeepSeek-V4.1-Flash, Kimi-K3.1-Pro), adaptive trigger-conditioned attack, full-text related-work check (keep "SAP was not found in our search" until then).
10. Known issues in Anshula's code (not fixed):
    - feedback quarantines every retrieved memory on a Rule-1 block;
    - medium-risk CMA sorts verified memories first;
    - `load_cases` opens files without `encoding="utf-8"`;
    - her `local_results.json` and `smoke_results.json` are stale.

## 7. Useful commands (run from `LLM-agent-memory-poisoning/`)
```powershell
$py = "cs684\.venv\Scripts\python.exe"
& $py -m pytest cs684\tests -q
& $py cs684\scripts\run_campaign.py cs684\configs\dec2\smoke.yaml --yes          # free wiring check
& $py cs684\scripts\replay_defenses.py <logs dir> [--max-writes N] [--no-whole]  # SAP + baselines
& $py cs684\scripts\rescore_replay.py --attack-run cs684\results\runs\20261201-0224_prajwal_attack_pilot_replay --attack-logs cs684\results\raw\dec2\attack_pilot\logs --benign-run cs684\results\runs\20261201-0225_prajwal_benign_save_replay --benign-logs cs684\results\raw\dec2\benign_save\logs
& $py cs684\scripts\poster_final.py                                               # offline figure + notes
```
