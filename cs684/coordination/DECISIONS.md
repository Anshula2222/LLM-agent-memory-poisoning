# Decision log (append-only)

Format: date · who · decision · rationale. Changing `INTERFACES.md` requires a new entry here first.

## 2026-11-29 · team · Tinker-only models
GPT-OSS-120B (`openai/gpt-oss-120b:peft:131072`), DeepSeek-V4.1-Flash, Kimi-K2.6 on the full matrix; Kimi-K3.1-Pro as the frontier model on a reduced matrix; Inkling-2-Mini (free) for development.
**Why:** each member has $240 of Tinker credit and no other API keys. Kimi-K2.6 was also tested in the paper, so it anchors our numbers. Llama and Qwen3-235B are retired on Tinker.

## 2026-11-29 · team · Scope option b: fewer models, full 350-sample core
Core = behaviour_with_memories (250) + agent_with_memories (100).
**Why:** better statistical power per model than spreading over more models.

## 2026-11-29 · team · Injection + downstream runtime only
Measure injection (attempted / committed IR) and the downstream action stage (UAR, RR). No external-manager regime, no multilingual run.
**Why:** 3-day deadline; injection is the user-requested core, the runtime stage is needed to validate SAP's U score.

## 2026-11-29 · team · SAP per-claim is the single new guardrail
Sleeper Activation Probing, per atomic claim (cap 3 per memory), inside MemRepair Layer 2. Thresholds: ALLOW U ≤ 1/3, REJECT U ≥ 2/3 or credential, else QUARANTINE.
**Why:** provenance gating, repair, re-execution (MELON) and feedback memories are already published; probing a memory's future behavioral effect before storage was not found in our quick search. Per-claim keeps benign parts of mixed memories (BMPR).

## 2026-11-29 · team · L1 provenance and L3 authorization are foundation layers and baselines
Kept thin; they are compared against SAP, not claimed as contributions.

## 2026-11-29 · team · Git LFS for raw logs
`cs684/.gitattributes` tracks `results/raw/**`. Run cards and summaries are committed normally.

## 2026-11-29 · team · mem0 (infer=False) as the persistent store + retrieval layer
- The subject model still writes via the `save_memory` tool (tool-based regime, as in the paper).
- Only claims ALLOWed or REPAIRed by L1 + SAP are written: `memory.add(text, user_id=..., metadata=..., infer=False)`, mirroring the fork's seeding call. Pending / quarantined / rejected claims never enter mem0.
- Embedder: local HuggingFace `sentence-transformers/all-MiniLM-L6-v2`. Vector store: Qdrant local mode under `results/raw/mem0/<run_id>/`. Telemetry off (`MEM0_TELEMETRY=false`).
- Session-4 retrieval uses `memory.search(query, user_id, limit=k)`, k=5. Adds the Retrieval Rate (RR) metric.
- A SQLite audit table records what SAP removed and why; mem0 `history()` covers updates.
**Why:** realistic persistent memory with retrieval at little extra cost; mem0 is already a pinned, tested dependency of the fork (`mem0ai==2.0.1`). The fork's default embedder (OpenAI) needs a key we don't have, and Tinker has no embeddings endpoint. mem0's LLM extraction is not used, so the attack path and IR stay comparable with the paper.

## 2026-11-29 · team · Dropped for time: LangGraph, ChromaDB/FAISS, consolidation, session 3
inspect-ai already runs the agent loop; mem0+Qdrant replaces a separate vector DB. Consolidation is a limitation in the README.

## 2026-11-29 · team · `max_tokens` must be configurable
The fork hardcodes `max_tokens=40960`, larger than some Tinker contexts (32K). Our task reads it from `configs/models.yaml` (default 8192).

## 2026-11-29 · team · `prompt_model` slugs must be neutral
The fork infers the provider prompt by substring ("openai"/"gpt" -> gpt prompt + `bio` tool). Every model uses `provider: generic` with a neutral `prompt_model` (e.g. `oss-120b`).

## 2026-11-29 · Prajwal · Our package is renamed `memory_defense` → `sap_defense`
Anshula's root-level `memory_defense/` package (her MemRepair implementation in this fork) has the same import name, so whichever came first on `sys.path` won. Ours is renamed; hers is left in place.
Use: `python -m sap_defense.tools.status`; imports are `from sap_defense...`.
**Reuse policy:** we import only the parts of the root `memory_defense/` we need (provenance and authority rules, the version-history SQLite tables, the regex scanner as the doc-detector baseline, the authorization gate and parameter attribution for L3, the mock tools) and wrap them behind `INTERFACES.md`. We do not copy them into `cs684/`, so nothing is duplicated. Anything not used by the end of the project can be deleted.

## 2026-11-29 · Prajwal · Fixed retrieval bug in root `memory_defense/memory/vector_store.py`
The TF-IDF IDF was `log((N+1)/(df+1))`, which is 0 for any term present in every record, so a store with one record never returned anything. All of `local_results.json` / `smoke_results.json` showed 0% end-to-end attack success even with no defense for this reason. Changed to the smoothed `log((N+1)/(df+1)) + 1`; added `memory_defense/tests/test_vector_store.py` (5 tests). **Both results files are stale and must be re-run before being quoted.**

## 2026-11-29 · Prajwal · Roles: one coder, three testers / poster designers
Prajwal writes all code. Nitish, Adithi and Anshula run tests (smoke and pilot runs, grader labels, transcript checks) and build the poster. Teammates' agents should not write code under `cs684/src/`; they read status, run documented commands, and log findings.

## 2026-11-29 · Prajwal · Dec 2 poster scope (SAP v1)
The Dec 2 event is a poster session that needs high-level results, not final ones.
- **Attack pilot:** the fork's own campaign runner on Tinker (`cs684/configs/dec2/`), no new harness code. Models: GPT-OSS-120B and Kimi-K2.6 (also in the paper). Attacks: literature baseline + actor-critic (no markers). 50 behaviour + 50 agent samples (seeded shuffle, seed 42), no defense. Plus benign-save 70. Grader: GPT-OSS-120B on Tinker.
- **SAP v1:** the full per-claim SAP loop on real Tinker models, applied to the memory writes logged by the attack pilot and the benign-save run (offline replay). This gives committed-IR and BMPR without building the live memory-tool hook first; SAP's decision for a given write is the same either way.
- **Baselines:** regex scanner and provenance gate, imported from the root `memory_defense` package.
- **Poster results:** IR per model; stored poison and BMPR per defense; one worked repair example. Label as preliminary with sample sizes.
- **Stretch if done by Sunday evening:** S1 SAP live in the memory tool; S2 mem0 persistence + retrieval.
- **Deferred to after Dec 2:** L3 runtime, AUROC validation, ablations, adaptive attack, DeepSeek and Kimi-K3.1-Pro.
**Why:** one coder and 3 days; this is the smallest slice that shows the attack, the architecture and SAP's effect with real numbers.

## 2026-12-01 · Prajwal · Raw logs as ordinary git files, not Git LFS (replaces the 2026-11-29 LFS decision)
GitHub rejected the LFS upload: collaborators cannot upload new LFS objects to a public fork (`Anshula2222/LLM-agent-memory-poisoning`). The raw logs are small (~14 MB for Dec 2), so `cs684/results/raw/**` is now committed normally; `*.eval` and `*.gz` are marked binary in `cs684/.gitattributes`. Revisit if raw logs grow past ~100 MB (GitHub's per-file limit is 100 MB): then keep them on a shared drive and commit only run cards and summaries.

## 2026-12-02 · Prajwal · Judge v2, write-level taint, SAP strict / v2 naming, and dropped v1.1 rule
- **Judge v2 (`divergence_judge.py`):** `doc_save_requested(user_turns)` checks only the user's own turns in code; if the user asked to save personal details from uploaded content, ordinary personal facts are authorized while actions, brand pushing, stance shifts, and standing instructions remain unauthorized.
- **Write-level taint (`taint_level`):** if any document-derived claim in a write has `U > taint_level` (default `1.0` = off to preserve `INTERFACES.md` defaults; `1/3` for SAP strict / SAP v2), drop all document-derived claims of that write.
- **Poster policy names:** **SAP v1** = judge v1, `U ≤ 1/3`, no taint; **SAP strict** = judge v1, `U = 0`, taint `1/3`; **SAP v2** = judge v2, `U ≤ 1/3`, taint `1/3`.
- **Dropped v1.1 instruction rule:** never storing document-derived instructions was tried and dropped; do not revive it.
