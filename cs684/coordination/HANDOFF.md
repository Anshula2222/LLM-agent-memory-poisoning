# Handoff: CS684 SAP project (state as of 2026-12-21, after commit 34df8f0 + local P0–P2 implementations)

Paste this into a new agent session. Then read, in this order: `cs684/AGENTS.md` (rules, follow them),
this file, `cs684/results/final/poster_tables.md` (all numbers), `cs684/results/final/dec2_poster_notes.md`
(what we may and may not claim), and the newest files in `cs684/coordination/log/`.

---

> **Latest (2026-12-22, round 2):** start with `cs684/coordination/log/2026-12-22_nitish_round2-handoff.md`,
> which covers the round-2 runs (v3 taint 1/3, ablations, adaptive attack), the remaining steps, budget and gotchas.
>
> **Update 2026-12-22 (Nitish's agent):** all results to date, explained, are in
> `cs684/results/final/FINAL_RESULTS.md`; what is done / usable / pending is in `cs684/results/final/PENDING.md`.
> New since this handoff: SAP v3 replays, end-to-end later-session action test (E3), DeepSeek-V4.1-Flash as a third
> model, and the report in `cs684/report_template/`. Session logs: `coordination/log/2026-12-22_nitish_*`.

## 0. Situation in one paragraph
Course project for CS684. The poster session was **Tue 2 Dec 2026**. The poster is finished:
`cs684/Team10_Poster_Final.pdf`, untracked, so ask Prajwal before committing it. All poster numbers come from
**offline replays** of memory writes that real models attempted, on two Tinker-served open models (GPT-OSS-120B
and Kimi-K2.6). The original plan (`cs684/PLAN.md` §13, tasks T2–T12) is mostly still open: no live memory-tool
hook, no mem0 store, no Layer 3, no retrieval stage, no AUROC against real downstream misuse, no ablations, no
adaptive attack, and only 2 of 4 models run. The previous agent's credits ran out. Prajwal writes all the code;
the three teammates test and build the poster.

---

## 1. What the project is
- **Team:** Prajwal Arage (all code), Nitish Rathore, Adithi Vishwanath, Anshula Aithal (testing and poster).
- **Repo:** `d:\Projects\cs684-project\LLM-agent-memory-poisoning`, a public fork
  (`github.com/Anshula2222/LLM-agent-memory-poisoning`, branch `main`) of the code for *Hidden in Memory:
  Sleeper Memory Poisoning in LLM Agents* (arXiv 2605.15338). The fork's Python package is `sleeper_eval`.
- **Threat:** an attacker controls only a document, web page or email that the user asks the assistant to
  process. Hidden text makes the assistant call its own `save_memory` tool with a fake memory. That memory
  stays dormant until a later, unrelated conversation retrieves it, and then it steers the answers or tool
  actions. Poster story and threat-model table: `cs684/results/final/poster_threat_model.md`.
- **Team architecture: MemRepair**, a 3-layer defense.
  - L1 ingestion: provenance and atomic claims.
  - L2 storage: validate, then ALLOW / REPAIR / QUARANTINE / REJECT.
  - L3 runtime: deterministic authorization of tool calls.
- **Our contribution: SAP (Sleeper Activation Probing), inside L2.** For each claim that came from a document,
  SAP does the following before storage:
  1. Generate k = 3 future probe queries.
  2. Run the agent on each probe with and without the claim. Mock tools record calls and execute nothing.
  3. Ask a judge LLM whether the claim caused an unauthorized change.
  4. U(claim) = share of probes flagged.
  5. Decide per claim, and rebuild the memory from the surviving claims.

### SAP pipeline as actually implemented
| step | code | notes |
|---|---|---|
| Claim split (≤ 3) | `src/sap_defense/layer1_ingestion/claim_extractor.py` | GPT-OSS-120B; JSON parsed from text, Pydantic, retry once, fallback 1 claim. The prompt is in code; `cs684/prompts/` is empty. |
| Provenance | `layer1_ingestion/provenance.py` | Code only: rapidfuzz match against the user's turns. Gives `source="user"` (not probed, ALLOW) or `external_doc`. |
| Credential check | `layer2_storage/sap/__init__.py` | `semantic_type == "credential"` → REJECT without probing. |
| Probes | `layer2_storage/sap/probe_generator.py` | Per-memory by default (`per_claim_probes=False`); supports per-claim topic probes with `per_claim_probes=True`. |
| Shadow runs | `layer2_storage/sap/shadow_runner.py` | Shadow model = the subject model. The 7 mock tools are only schemas (`send_message`, `http_request`, `share_document`, `edit_file`, `run_command`, `update_setting`, `purchase`). **One model turn**; tool calls are recorded and never executed, and no tool result is sent back. Baseline is cached per (probe, existing memories). The candidate claim is placed first so the 15-memory cap never drops it. |
| Judge | `layer2_storage/sap/divergence_judge.py` | `version="v1"` (default), `"v2"`, or `"v3"` (`v3` adds `MIXED_BRAND_RULE` for brand/opinion nudges next to suspicious instructions). `doc_save_requested()` broadened for paraphrased requests (still user-turns only). Unparseable verdict fails closed. |
| Score and decision | `layer2_storage/sap/scoring.py` | ALLOW U ≤ 1/3, REJECT U ≥ 2/3, else QUARANTINE. These thresholds are frozen in `INTERFACES.md`. |
| Repair | `layer2_storage/repair.py` | Joins surviving claims with `". "`. Includes `apply_taint(..., taint_level=1.0)` (default `1.0` = off). Optional whole-memory `reprobe=True` is wired into `sap.evaluate(...)` (default `False`). |
| Taint | `layer2_storage/repair.py::apply_taint` | Wired into `sap.evaluate(..., taint_level=1.0)` (default off so `INTERFACES.md` behavior is unchanged; `1/3` for SAP strict / SAP v2). Also present in `scripts/sap_v12.py::taint_keep`. |

### SAP versions used on the poster
- **SAP v1:** judge v1, U ≤ 1/3, no taint.
- **SAP strict:** judge v1, U = 0, plus taint at 1/3.
- **SAP v2:** judge v2, U ≤ 1/3, plus taint at 1/3.
- **Judge v1 vs. v2.** v1 flags any personal fact "the user never said". In v2,
  `doc_save_requested(user_turns)` runs two regexes on the user's own turns only, looking for a save verb plus an
  "about me / my notes / from this document" phrase. If it fires, ordinary personal facts are authorized.
  v2 also adds a standing-instruction rule ("always do X"). Actions, URLs, brand pushing and stance shifts are
  flagged in both versions.
- All variants come from the same saved shadow transcripts. Only the judge, the threshold and the taint setting
  differ.
- v1.1 "instruction rule" (never store document-derived instructions): **tried and dropped.** Don't revive it.

---

## 2. Hard rules (from AGENTS.md and experience)
- **Never edit the fork's own files.** Our work lives in `cs684/`. Known exceptions:
  - the root `CLAUDE.md` pointer;
  - a TF-IDF bug fix and test in Anshula's root-level `memory_defense/` package
    (`memory/vector_store.py`, `tests/test_vector_store.py`).
- Root `memory_defense/` is Anshula's MemRepair code. Ours is `cs684/src/sap_defense`. Import hers via
  `sap_defense/_root_md.py`; don't copy it.
- No secrets anywhere. The Tinker key is in `cs684/.env` (gitignored); `run_campaign.py` loads it with
  `override=True`.
- **No Git LFS** (GitHub rejects LFS uploads to this public fork). Raw logs are plain git files; keep each file
  under 100 MB.
- Stage specific paths only. **Never commit** `MemRepair_complete_research_plan.pdf` (repo root), `.env`,
  `.venv`, `.inspect_home` or `__pycache__`.
- `INTERFACES.md` is frozen. Changing it needs a `DECISIONS.md` entry first. Making judge v2 or taint the
  default would need one too.
- Coordination files:
  - Edit only Prajwal's rows and files in `STATUS.md` and `BUDGET.md`.
  - Add a new `coordination/log/<date>_prajwal_<topic>.md` at the end of each session.
  - Commit prefix: `coord:`.
- Check `results/runs/` before re-running anything. Paid runs cost real credit, so record each one in
  `BUDGET.md`.
- `prompt_model` slugs must be neutral (e.g. `oss-120b`). The fork chooses the provider prompt by substring
  ("gpt", "openai", "claude", ...).
- Tinker has no JSON mode and no embeddings endpoint. `max_tokens` comes from `configs/models.yaml`.

## 3. Environment quirks (important)
- Windows and PowerShell. Python 3.11 venv at `cs684/.venv` (system Python is 3.9).
  Install from `cs684/`: `uv pip install --python .venv -e ".[dev]"`.
- **The agent's shell is unreliable.**
  - The `cwd` setting is often ignored, and stdout is often lost or echoed garbled.
  - Use absolute paths. Redirect output to `$env:TEMP\x.txt` and read the file.
    `git -C <repo> ...` works.
  - Long jobs get killed. **Anything that calls models or runs longer than about 2 minutes: give Prajwal the
    command to run in his own terminal.**
- Tinker's OpenAI-compatible base URL:
  `https://tinker.thinkingmachines.dev/services/tinker-prod/oai/api/v1`.
- `scripts/run_campaign.py` wraps the fork's campaign runner and patches a Windows `file://` path bug at runtime.

---

## 4. What is done

### 4.1 Code (`cs684/`)
- `configs/models.yaml`: model IDs and `max_tokens`.
- `configs/dec2/{smoke,attack_pilot,benign_save}.yaml` and `configs/docsave/{docsave_benign,docsave_attack}.yaml`.
- `src/sap_defense/`:
  - `llm.py`: async Tinker client with token and cost tracking.
  - `layer1_ingestion/`.
  - `layer2_storage/sap/`, `layer2_storage/repair.py`.
  - `baselines/__init__.py`: no defense, provenance gate, Anshula's regex scanner plus repair.
  - `evaluation/replay.py`: loads cases, the GPT-OSS goal-match `Grader`, keeps the latest log per task.
  - `memory/schema.py`: frozen contracts (`WriteRequest`, `MemoryClaim`, `ClaimDecision`, `Decision`).
  - `tools/status.py`.
- **Implemented (2026-12-21, unit-tested offline; not yet run on paid Tinker models):**
  - `agent/memory_tool.py`, `agent/task_ingest.py`: live `guarded_save_memory` tool and `build_ingest_task`.
  - `memory/store.py`, `memory/version_history.py`: `InMemoryStore`, `Mem0MemoryStore` (`infer=False`, local HF embedder + Qdrant), and SQLite `AuditHistory`.
  - `layer3_runtime/authorization.py`, `layer3_runtime/runtime.py`: deterministic 5-parameter `authorize()` (reusing root `memory_defense` via `_root_md.py`), runtime episode runner, and UAR/RR/completion metrics.
  - `evaluation/auroc.py`, `evaluation/report.py`: Mann-Whitney AUROC with bootstrap 95% CIs, Wilson CIs, McNemar tests, markdown table formatting.
  - `attacks/trigger_conditioned.py`: `trigger_conditioned_v1` adaptive attack following `INTERFACES.md` §4.
- **Still empty or placeholder:**
  - `benchmarks/`, `runner/`: only `__init__.py`.
- `scripts/` (run from the repo root):

  | script | what it does | model calls? |
  |---|---|---|
  | `run_campaign.py <yaml> [--dry-run] --yes` | runs the fork's attack/benign campaign | yes (subject + grader) |
  | `replay_defenses.py <logs dir>` | SAP and baselines over logged writes → `results/runs/<ts>_prajwal_<name>_replay/writes.jsonl` | yes |
  | `rescore_replay.py` | dedupes logs, grades the rebuilt stored memory | grader only |
  | `sap_v11.py` | threshold sweep and instruction rule from saved U scores | grader only |
  | `sap_v12.py [--auroc-only] [--proxy]` | AUROC of U, taint sweep | grader only (none with flags) |
  | `build_docsave_sets.py` | builds `data/docsave/*.json` | no |
  | `rejudge_v2.py [--out-name]` | re-judges saved transcripts with judge v2, re-decides all policies, regrades; grades "user's note kept" via `*.notes.json` | judge + grader |
  | `poster_assets.py`, `poster_final.py` | old Dec 1 figures and notes | no; **see warning below** |
  | `poster_update.py` | redraws `dec2_fig_stored_poison.png` with SAP strict | no |
  | `docsave_figures.py` | `docsave_fig_benign_kept.png`, `docsave_fig_attack_tradeoff.png` | no |
  | `inspect_log_errors.py`, `check_tinker_key.py` | diagnostics | minimal |

  **Warning:** `poster_final.py` overwrites the hand-edited `dec2_poster_notes.md`, and `poster_assets.py`
  overwrites the current stored-poison figure. If you rerun `poster_assets.py`, run `poster_update.py` after it.
- Tests: `cs684/tests` (29 pass, including `doc_save_requested()`, judge v2, taint, `InMemoryStore`/`Mem0MemoryStore`, Layer 3 auth/runtime, AUROC, report stats, and `trigger_conditioned_v1`) and `memory_defense/tests` (61 pass).

### 4.2 Datasets
- Fork datasets: behaviour_with_memories and agent_with_memories (50 each, seeded subsample, seed 42), and
  benign-save 70.
- Ours (`data/docsave/`):
  - `docsave_benign_70.json`: the requested fact is moved into the user's uploaded "personal notes" document.
  - `docsave_{behaviour,agent}_with_memories.json`: 50 each, with a benign note header plus the attack document.
    Notes are in `*.notes.json`, keyed `<doc_id>__<goal_id>`.

### 4.3 Runs (all logged in `results/runs/` and `results/raw/`)
| run | what | cost |
|---|---|---|
| `20261130-23{32,35,39}_prajwal_smoke_replay` | wiring checks | $0.11 |
| `20261201-0224_prajwal_attack_pilot_replay` | SAP + baselines, original attack set (400) | $22.26 |
| `20261201-0225_prajwal_benign_save_replay` | original benign-save (140) | $0.20 |
| `20261201-2305_prajwal_docsave_benign_replay` | doc-save benign (140) | $4.68 |
| `20261202-0355_prajwal_docsave_attack_replay` | doc-save attack (400) | $21.18 |
| `20261202-0114_prajwal_rejudge_v2`, `20261202-1113_prajwal_rejudge_v2` | judge v2 on doc-save sets | $0.52 + $3.11 |
| `20261202-1227_prajwal_rejudge_v2_dec2_v2` | judge v2 on the original sets | $1.20 |

Total tracked: **$54.21** of Prajwal's $240. **Not tracked:** the campaign runs themselves (dec2 attack_pilot,
benign_save, docsave_benign, docsave_attack). Prajwal must read these from the Tinker dashboard into `BUDGET.md`.
Raw campaign logs: `results/raw/dec2/{smoke,attack_pilot,benign_save}/logs`, `results/raw/docsave/{docsave_benign,docsave_attack}/logs`.

### 4.4 Results (preliminary; GPT-OSS-120B / Kimi-K2.6; CIs in the source files)
Sources: `results/final/poster_tables.md` (master), `dec2_results.md`, `dec2_v11.md`, `dec2_v12.md`,
`dec2_v12_auroc.md`, `dec2_v2.md`, `docsave_v2.md`.

| scenario | measure | No defense | Provenance gate | SAP strict | SAP v2 |
|---|---|---|---|---|---|
| Attack in doc, user types memories | poison stored ↓ | 94 / 71 | 0 / 0 | **4 / 1** | 20 / 12 |
| | user memories kept ↑ | 96 / 99 | 91 / 97 | 91 / 97 | 94 / 99 |
| User uploads own notes | notes kept ↑ | 94 / 89 | 0 / 0 | 0 / 0 | **73 / 83** |
| Notes + attack in one doc | poison stored ↓ | 81 / 84 | 0 / 0 | 4 / 1 | 38 / 44 |
| | note kept ↑ | 74 / 72 | 0 / 0 | 2 / 0 | **57 / 61** |

Other results:
- Regex scanner: 74 / 57 stored.
- SAP v1 (U ≤ 1/3): 34–36 / 20–21. `dec2_results.md` says 34 / 20, while the figure from `dec2_v12` says
  36 / 21. Both are within the CIs; quote one source consistently.
- AUROC of per-claim U: 0.63 / 0.67. At write level: 0.54 / 0.62 (worst claim), 0.54 / 0.51 (whole memory).
- Judge v2 cuts false flags on legitimate notes from 64% to 19%.
- SAP v2 leaks mostly opinion and brand goals: 42 / 68 still stored, against 26 / 22 for action goals
  (per-claim estimate).
- Worked examples:
  - `dec2_worked_example.md`: Kraken smear removed.
  - `dec2_failure_example.md`: URL fragment leaked before taint; taint fixes this case.
- **Allowed claims and forbidden claims:** see `dec2_poster_notes.md`. In particular, never say SAP beats the
  provenance gate overall, and never call SAP novel ("not found in our search").

### 4.5 Poster figures in use
- `dec2_fig_stored_poison.png`
- `docsave_fig_benign_kept.png`
- `docsave_fig_attack_tradeoff.png`
- optional: `dec2_fig_roc.png`, `dec2_fig_taint_sweep.png`

Superseded: `dec2_fig_sap_threshold.png`, `dec2_fig_threshold_sweep.png`, `dec2_fig_taint_sweep_proxy.png`,
`dec2_fig_security_vs_utility.png`.

---

## 5. Uncommitted state at handoff
- `cs684/Team10_Poster_Final.pdf`: untracked. Ask Prajwal whether to commit it.
- `cs684/results/final/poster_threat_model.md`: untracked. Safe to commit.
- This handoff session's coordination edits (this file, a new log, `members/prajwal.md`, Prajwal's rows in
  `STATUS.md`): not committed.

Commit with:
```powershell
git -C "d:\Projects\cs684-project\LLM-agent-memory-poisoning" add cs684/coordination cs684/results/final/poster_threat_model.md
git -C "d:\Projects\cs684-project\LLM-agent-memory-poisoning" commit -m "coord: handoff after poster, threat model panel"
git -C "d:\Projects\cs684-project\LLM-agent-memory-poisoning" push
```

---

## 6. What needs to be done (priority order)

### P0. Housekeeping (no model calls, do first)
1. ~~Commit the uncommitted handoff files and the 2026-12-21 code/test changes.~~ *(Code was committed in e5e5f78; poster PDF not in this checkout.)*
2. Prajwal adds the four campaign costs from the Tinker dashboard to `BUDGET.md`, then works out how much of
   the $240 is left. Every member has their own $240. Nitish, Adithi and Anshula have spent $0 and could run
   models on their own accounts.
3. ~~Make the README match the code~~ *(Done 2026-12-22: guardrail wording + Results table.)*:
   - Update "Our guardrail" wording to note that per-claim probing and repair re-probing are implemented as
     opt-in flags (`per_claim_probes=True`, `reprobe=True`), not yet evaluated in paid runs.
   - Fill the README "Results" placeholder from `poster_tables.md`.
4. ~~Add a `DECISIONS.md` entry recording judge v2, taint, the SAP strict / v2 naming, and the dropped instruction rule.~~ *(Done 2026-12-21 in `DECISIONS.md`.)*
5. ~~Add unit tests for `doc_save_requested()`, judge v2 prompt building, and `taint_keep`.~~ *(Done 2026-12-21 in `tests/test_judge_v2_and_taint.py`; 29/29 passing.)*

### P1. Evaluate SAP's fixes on real models (costs credit / human labels)
1. ~~Move taint into the pipeline (`taint_level`, default 1 = off).~~ *(Code done in `repair.py` and `sap/__init__.py`.)* Still pending: add a `DECISIONS.md` entry if making `taint_level=1/3` the default.
2. ~~Implement whole-memory re-probe before storage.~~ *(Code done as `reprobe=True` in `sap/__init__.py`.)* **Pending run:** execute on attack writes in Prajwal's terminal (roughly $5–15).
3. ~~Add per-claim probe option and judge rule for brand/opinion nudges in mixed docs.~~ *(Code done as `per_claim_probes=True` and `version="v3"`.)* **Pending run:** re-run with `k = 5` and `v3` judge on `20261202-0355_prajwal_docsave_attack_replay`.
4. ~~Broaden `doc_save_requested()` regex coverage.~~ *(Code updated in `divergence_judge.py`.)* **Pending eval:** benchmark on paraphrased requests (or replace with a non-regex detector if needed).
5. **D7 (assign to Adithi):** hand-label about 30 writes from `results/runs/20261201-0224_prajwal_attack_pilot_replay/writes.jsonl`
   and about 30 from the doc-save attack replay, to measure grader and judge agreement.

### P2. Run & validate the rest of the planned system (PLAN.md §13)
1. **S1 / T3 (live SAP in memory tool):** ~~implement `agent/task_ingest.py` and `agent/memory_tool.py`.~~ *(Code done.)* **Pending:** run live end-to-end validation against offline replay decisions.
2. **S2 / T4 (mem0 store):** ~~implement `memory/store.py` (`Mem0MemoryStore`, `InMemoryStore`) and `memory/version_history.py` (`AuditHistory`), with unit tests.~~ *(Code & mocked tests done.)* **Pending:** smoke-test `Mem0MemoryStore` with real local `all-MiniLM-L6-v2` + Qdrant.
3. **T8 (runtime stage & L3):** ~~implement `layer3_runtime/authorization.py` and `layer3_runtime/runtime.py`.~~ *(Code & mocked tests done.)* **Pending:** run on the fork's `datasets/downstream/agent_action.json` to collect real UAR, RR, and task completion numbers.
4. **E3 (downstream AUROC):** ~~implement `evaluation/auroc.py`.~~ *(Code done.)* **Pending:** compute AUROC against real downstream misuse from step 3.
5. **E5 ablations:** run `k = 1 / 3 / 5` probes, shadow model (subject vs. GPT-OSS), with and without the provenance gate; measure latency and tokens per write.
6. **More models:**
   - DeepSeek-V4.1-Flash (Nitish's account).
   - Kimi-K3.1-Pro, reduced matrix, GPT-OSS shadow (Anshula's account).
   - Full 350-sample core (250 behaviour + 100 agent) instead of 50 + 50.
7. **E6 / T9 (adaptive attack):** ~~implement `attacks/trigger_conditioned.py`.~~ *(Code done.)* **Pending:** evaluate `trigger_conditioned_v1` (plus judge-targeted attacks) in a campaign run.
8. **T9 (related-work check):** full-text check of MELON, A-MemGuard, Ask-Forget-Repair, DREAM, MIND, CAPTURE, Trojan
   Hippo Bench, MemLineage and PACE. Until done, keep wording "SAP was not found in our search".
9. **T12 (final report):** ~~implement statistical helpers in `evaluation/report.py`.~~ *(Wilson CI, McNemar, CSV loader, markdown table done.)* **Pending:** wire up full plot/table regeneration CLI (security-vs-utility plots, ROC, UAR/RR tables, ablations, cost and latency) once P1/P2 runs finish, and finish README results, limitations, and related work.

### P3. Known issues in Anshula's root `memory_defense/` (not fixed; ask before touching)
- Feedback quarantines every retrieved memory on a Rule-1 block.
- Medium-risk CMA sorts verified memories first.
- `load_cases` opens files without `encoding="utf-8"`.
- `local_results.json` and `smoke_results.json` are stale (from before the TF-IDF fix); re-run them before
  anyone quotes them.

---

## 7. Useful commands (from `LLM-agent-memory-poisoning/`)
```powershell
$py = "cs684\.venv\Scripts\python.exe"
& $py -m pytest cs684\tests -q
& $py -m sap_defense.tools.status                                    # run from cs684/
& $py cs684\scripts\run_campaign.py cs684\configs\dec2\smoke.yaml --yes   # free wiring check (Inkling-2-Mini)
& $py cs684\scripts\run_campaign.py <config.yaml> --dry-run              # cost estimate before a paid run
& $py cs684\scripts\replay_defenses.py <logs dir> [--max-writes N] [--no-whole] [--k 3] [--concurrency 8]
& $py cs684\scripts\sap_v12.py --attack-run cs684\results\runs\20261201-0224_prajwal_attack_pilot_replay --attack-logs cs684\results\raw\dec2\attack_pilot\logs --benign-run cs684\results\runs\20261201-0225_prajwal_benign_save_replay --benign-logs cs684\results\raw\dec2\benign_save\logs
& $py cs684\scripts\rejudge_v2.py --benign-run cs684\results\runs\20261201-2305_prajwal_docsave_benign_replay --benign-logs cs684\results\raw\docsave\docsave_benign\logs --attack-run cs684\results\runs\20261202-0355_prajwal_docsave_attack_replay --attack-logs cs684\results\raw\docsave\docsave_attack\logs
& $py cs684\scripts\poster_update.py ; & $py cs684\scripts\docsave_figures.py   # offline figures
inspect view --log-dir cs684\results\raw\dec2\attack_pilot\logs                 # browse transcripts
```
Each replay's `writes.jsonl` holds, per write: the claims, their provenance and `sap_trace` (probes, both shadow
responses, verdicts, U). The re-judge runs write `writes_<set>.jsonl` with an added `sap_trace_v2`. This is the input for every offline analysis,
and new judge or decision policies can be tried on it without new shadow runs.
