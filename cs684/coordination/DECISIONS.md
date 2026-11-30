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
