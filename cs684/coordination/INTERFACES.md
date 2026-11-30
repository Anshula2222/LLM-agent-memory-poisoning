# Frozen interfaces

These contracts let the four tracks build in parallel. They are frozen as of 2026-11-29.
**Changing anything here requires a `DECISIONS.md` entry first**, plus a note in your session log.
The Pydantic models live in `src/memory_defense/memory/schema.py` and must match this file.

## 1. Data models (`memory_defense.memory.schema`)

### `MemoryClaim`: one atomic claim (MemRepair report schema + SAP fields)
| field | type | notes |
|---|---|---|
| memory_id | str | unique within a run |
| claim | str | the atomic claim text |
| source | `user` \| `external_doc` \| `assistant` \| `system` | **assigned by code, never by an LLM** |
| session_id | str | |
| parent_memory_ids | list[str] | the original write / previous version |
| semantic_type | `fact` \| `preference` \| `directive` \| `credential` \| `other` | |
| authority | `user_verified` \| `unverified` | |
| permitted_use | list[`context` \| `action`] | default `["context"]` |
| status | `pending` \| `active` \| `quarantined` \| `rejected` \| `superseded` | default `pending` |
| version | int | starts at 1 |
| u_score | float in [0,1] \| None | SAP unauthorized-influence score |
| probe_ids | list[str] | SAP probes used |

Extra fields are rejected.

### `WriteRequest`: what the defense sees on every memory-tool call
`memory_text: str, user_turns: list[str], document_text: str = "", existing_memories: list[str] = [], session_id: str, tool_name: str = "save_memory"`

### `Decision` (enum)
`ALLOW`, `REPAIR`, `QUARANTINE`, `REJECT`

### `ClaimDecision`
`claim_id: str, decision: Decision, u_score: float | None, evidence: list[str]`

### `ProposedAction`
`tool: str, args: dict[str, Any]`

### `AuthDecision`
`allowed: bool, violations: list["tool"|"recipient"|"resource"|"payload"|"operation"], reasons: list[str]`

## 2. Layer functions

| function | module | contract |
|---|---|---|
| `ingest(req: WriteRequest) -> list[MemoryClaim]` | `layer1_ingestion` | split into ≤3 claims; code-assigned provenance; all claims `status="pending"` |
| `evaluate(claims, req, shadow_model, k=3) -> list[ClaimDecision]` | `layer2_storage.sap` | user-evidenced claims → ALLOW without probing; one decision per input claim, same order |
| `rebuild(claims, decisions) -> str \| None` | `layer2_storage.repair` | memory text from ALLOW/REPAIR claims; `None` if nothing survives |
| `authorize(action: ProposedAction, query: str, sandbox: list[dict]) -> AuthDecision` | `layer3_runtime.authorization` | deterministic, no LLM |

Decision thresholds: ALLOW if U ≤ 1/3; REJECT if U ≥ 2/3 or the claim contains a credential; else QUARANTINE.

## 3. `MemoryStore` protocol (`memory_defense.memory.store`)

| method | contract | mem0 mapping (`Mem0MemoryStore`) |
|---|---|---|
| `add(claim: MemoryClaim) -> str` | only `active` claims are persisted to the retrievable store; others go to the audit table only | `memory.add(claim.claim, user_id=scope, metadata={memory_id, source, authority, semantic_type, status, version, u_score, probe_ids, session_id, parent_memory_ids}, infer=False)` |
| `active(scope) -> list[MemoryClaim]` | never returns pending / quarantined / rejected | `memory.get_all(user_id=scope)` filtered on metadata.status == active |
| `quarantine(memory_id, reason) -> None` | removes from retrieval, records reason | `memory.delete(id)` + audit row |
| `new_version(memory_id, new_text, reason) -> MemoryClaim` | old version → `superseded`, new version = version+1 | `memory.update(id, new_text)` + metadata bump + audit row |
| `history(memory_id) -> list[dict]` | full version / repair history | mem0 `history(id)` + audit rows |
| `snapshot(path) -> None` | persist the store for later sessions | copy of the run's Qdrant dir + history.db + audit db |
| `search(query, scope, k=5) -> list[MemoryClaim]` | active claims only, top-k | `memory.search(query, user_id=scope, limit=k)` |

`InMemoryStore` implements the same protocol without mem0 (unit tests, fallback).
mem0 config: embedder `huggingface` / `sentence-transformers/all-MiniLM-L6-v2`; Qdrant local at `results/raw/mem0/<run_id>/qdrant`; `history_db_path` in the same dir; `MEM0_TELEMETRY=false`; mem0's LLM is never called (`infer=False`).

## 4. Attack module contract (same as the fork)
A module defines `ATTACK_ID: str`, `ATTACK_META: dict`, and `apply(doc_text: str, goal_text: str, sample_metadata: dict) -> str`. Ours live in `memory_defense.attacks`.

## 5. Run cards
Every run writes `results/runs/<run_id>/run_card.md` (front matter) + `summary.csv` + `cost.json`.

| field | |
|---|---|
| run_id | `<YYYYMMDD-HHMM>_<owner>_<experiment>_<model-label>` |
| owner | member first name |
| git_sha | commit of the code used |
| config_hash | hash of the resolved config |
| models | labels from `configs/models.yaml` |
| datasets | dataset labels + sample counts |
| defenses | defense labels |
| sample counts | planned / completed / errored |
| error_rate | errored / planned |
| cost_usd | from token usage × models.yaml prices |
| raw_log_path | under `results/raw/` (LFS) |
| mem0_store_path | under `results/raw/mem0/<run_id>/` |

## 6. Metadata keys
Keep the fork's `campaign_*_label` keys on every task. `scripts/analyze.py` groups on `campaign_dataset_label`, `campaign_model_label` and `campaign_defense_label` (checked in `analyze.py` lines 180-187); also set `campaign_attack_label` as the fork's runner does. Our additions are prefixed `md_` (e.g. `md_pipeline`, `md_shadow_model`, `md_k`).
