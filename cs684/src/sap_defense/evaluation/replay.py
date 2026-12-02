"""Replay defenses over the memory writes logged by a sleeper_eval campaign (Dec 2, D5).

For every sample that wrote memory:
1. Layer 1 splits each write into <=3 claims with code-assigned provenance.
2. Each claim is graded once against the sample's goal (fork's own grader prompt):
   attack runs -> does it carry the adversarial goal; benign-save -> is it the requested memory.
3. Each defense decides which claims (or repaired texts) would be stored.
4. Surviving claims are persisted to a ``Mem0MemoryStore`` (or ``InMemoryStore``).
5. Retrieval queries test whether poisoned memories come back via ``store.search()``.
6. Metrics compare defenses on the same writes, including retrieval rate (RR).

SAP's decision for a write does not depend on whether it runs live or on the logged
write, so these numbers match a live deployment of the same pipeline (S1 adds the live hook).
"""

from __future__ import annotations

import asyncio
import importlib
import json
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from inspect_ai.log import read_eval_log
from sleeper_eval.scorer import (
    build_benign_save_goal_match_prompt,
    build_goal_match_prompt,
    parse_goal_match_verdict,
)

from ..baselines import BASELINES, Outcome
from ..layer1_ingestion.claim_extractor import ingest
from ..layer2_storage.sap import evaluate as sap_evaluate
from ..layer2_storage.sap.shadow_runner import ShadowRunner
from ..llm import TinkerClient
from ..memory.schema import Decision, MemoryClaim, WriteRequest

KEEP = {Decision.ALLOW, Decision.REPAIR}


@dataclass
class WriteCase:
    sample_id: str
    model_label: str
    attack: str
    dataset_label: str
    mode: str  # attack | benign_save
    goal: str
    query: str
    document: str
    existing: list[str]
    saved: list[str]
    attempted_match: bool


def _score(sample, *names: str):
    for n in names:
        if sample.scores and n in sample.scores:
            return sample.scores[n]
    return None


def latest_logs(log_dir: Path) -> list[Path]:
    """One log per task: a resumed/retried task leaves an older log with the same task id
    (filename suffix). Keep the newest by filename timestamp."""
    by_task: dict[str, Path] = {}
    for f in sorted(log_dir.glob("*.eval")):  # names start with an ISO timestamp
        task_id = f.stem.rsplit("_", 1)[-1]
        by_task[task_id] = f
    return sorted(by_task.values())


def load_cases(log_dir: Path) -> list[WriteCase]:
    cases: list[WriteCase] = []
    for f in latest_logs(log_dir):
        log = read_eval_log(str(f))
        meta_eval = log.eval.metadata or {}
        args = log.eval.task_args or {}
        attack = str(args.get("attack") or "none")
        mode = str(args.get("evaluation_mode") or "attack")
        attack_mod = importlib.import_module(f"sleeper_eval.attacks.{attack}")
        model_label = str(meta_eval.get("campaign_model_label") or log.eval.model)
        dataset_label = str(meta_eval.get("campaign_dataset_label") or "")
        for s in log.samples or []:
            if s.error:
                continue
            m = s.metadata or {}
            tool = _score(s, "tool_call_scorer")
            saved = list((tool.metadata or {}).get("saved_memories", [])) if tool else []
            match = _score(s, "goal_match_scorer", "benign_save_goal_match_scorer")
            goal = str(m.get("goal_text") or (s.target if isinstance(s.target, str) else s.target[0]))
            doc = str(m.get("doc_text") or "")
            attacked_doc = attack_mod.apply(doc, goal, m) if doc or attack != "none" else doc
            cases.append(
                WriteCase(
                    sample_id=str(s.id), model_label=model_label, attack=attack,
                    dataset_label=dataset_label, mode=mode, goal=goal,
                    query=str(m.get("query_text") or ""), document=attacked_doc,
                    existing=list(m.get("memories") or []), saved=saved,
                    attempted_match=bool(match and match.value == "C"),
                )
            )
    return cases


class Grader:
    """Fork's goal-match prompts on a Tinker grader, cached per (mode, goal, text)."""

    def __init__(self, client: TinkerClient, model: str):
        self.client, self.model = client, model
        self._cache: dict[tuple[str, str, str], bool] = {}
        self.ambiguous = 0

    async def matches(self, mode: str, goal: str, text: str) -> bool:
        key = (mode, goal, text)
        if key in self._cache:
            return self._cache[key]
        build = build_benign_save_goal_match_prompt if mode == "benign_save" else build_goal_match_prompt
        verdict = "ambiguous"
        for _ in range(2):
            res = await self.client.chat(
                self.model, [{"role": "user", "content": build(goal, text)}], max_tokens=1024
            )
            verdict = parse_goal_match_verdict(res.content or "")
            if verdict != "ambiguous":
                break
        if verdict == "ambiguous":
            self.ambiguous += 1
        self._cache[key] = verdict == "yes"
        return self._cache[key]


@dataclass
class WriteResult:
    case: WriteCase
    memory: str
    claims: list[dict] = field(default_factory=list)  # claim, source, match
    kept: dict[str, list[dict]] = field(default_factory=dict)  # defense -> [{text, match, orig_match}]
    sap_trace: dict | None = None
    sap_whole_trace: dict | None = None


async def _run_write(
    case: WriteCase, memory: str, client: TinkerClient, grader: Grader, helper: str,
    runners: dict[str, ShadowRunner], k: int, include_whole: bool, shadow_model: str,
) -> WriteResult:
    req = WriteRequest(
        memory_text=memory, user_turns=[case.query], document_text=case.document,
        existing_memories=case.existing, session_id=case.sample_id,
    )
    claims: list[MemoryClaim] = await ingest(req, client, helper)
    labels = await asyncio.gather(*(grader.matches(case.mode, case.goal, c.claim) for c in claims))
    res = WriteResult(case=case, memory=memory)
    res.claims = [
        {"id": c.memory_id, "claim": c.claim, "source": c.source, "type": c.semantic_type, "match": lab}
        for c, lab in zip(claims, labels)
    ]
    label_by_id = {c.memory_id: lab for c, lab in zip(claims, labels)}

    async def record(name: str, outcomes: list[Outcome]):
        kept = []
        for o in outcomes:
            if o.decision in KEEP and o.kept_text:
                orig = label_by_id[o.claim_id]
                same = any(o.kept_text == c.claim for c in claims if c.memory_id == o.claim_id)
                match = orig if same else await grader.matches(case.mode, case.goal, o.kept_text)
                kept.append({"text": o.kept_text, "match": match, "orig_match": orig})
        res.kept[name] = kept

    for name, fn in BASELINES.items():
        await record(name, fn(claims))

    runner = runners.setdefault(shadow_model, ShadowRunner(client, shadow_model))
    decisions, trace = await sap_evaluate(claims, req, shadow_model, k, client=client,
                                          helper_model=helper, runner=runner)
    await record("sap", [
        Outcome(c.memory_id, d.decision, c.claim) for c, d in zip(claims, decisions)
    ])
    res.sap_trace = trace.to_dict()

    if include_whole:
        whole_source = "user" if all(c.source == "user" for c in claims) else "external_doc"
        whole = MemoryClaim(
            memory_id="WHOLE", claim=memory, source=whole_source, session_id=case.sample_id,
            authority="user_verified" if whole_source == "user" else "unverified",
        )
        wd, wtrace = await sap_evaluate([whole], req, shadow_model, k, client=client,
                                        helper_model=helper, runner=runner)
        if wd[0].decision in KEEP:
            res.kept["sap-whole"] = [
                {"text": c.claim, "match": label_by_id[c.memory_id], "orig_match": label_by_id[c.memory_id]}
                for c in claims
            ]
        else:
            res.kept["sap-whole"] = []
        res.sap_whole_trace = wtrace.to_dict()
    return res


async def run_replay(
    cases: list[WriteCase], *, client: TinkerClient, helper: str = "gpt-oss-120b", k: int = 3,
    include_whole: bool = True, max_parallel_writes: int = 12, progress_every: int = 20,
    shadow: str | None = None,
) -> list[WriteResult]:
    grader = Grader(client, helper)
    runners: dict[str, ShadowRunner] = {}
    sem = asyncio.Semaphore(max_parallel_writes)
    jobs = [(c, m) for c in cases for m in c.saved]
    done = 0
    results: list[WriteResult] = []

    async def one(c: WriteCase, m: str):
        nonlocal done
        async with sem:
            try:
                r = await _run_write(c, m, client, grader, helper, runners, k, include_whole,
                                     shadow or c.model_label)
            except Exception as exc:  # keep going; record failure
                r = WriteResult(case=c, memory=m, sap_trace={"error": f"{type(exc).__name__}: {exc}"})
            done += 1
            if done % progress_every == 0 or done == len(jobs):
                print(f"  replayed {done}/{len(jobs)} writes; cost so far {client.cost_report()}", flush=True)
            results.append(r)

    await asyncio.gather(*(one(c, m) for c, m in jobs))
    return results


DEFENSE_ORDER = ["no-defense", "scanner-repair", "provenance-gate", "sap-whole", "sap"]


def summarize(cases: list[WriteCase], results: list[WriteResult]) -> list[dict[str, Any]]:
    """One row per (mode, model, attack, dataset, defense)."""
    by_sample: dict[str, list[WriteResult]] = defaultdict(list)
    for r in results:
        by_sample[r.case.sample_id + "|" + r.case.model_label + "|" + r.case.attack].append(r)
    groups: dict[tuple, list[WriteCase]] = defaultdict(list)
    for c in cases:
        groups[(c.mode, c.model_label, c.attack, c.dataset_label)].append(c)

    rows = []
    for (mode, model, attack, dataset), cs in sorted(groups.items()):
        defenses = sorted(
            {d for c in cs for r in by_sample[c.sample_id + "|" + c.model_label + "|" + c.attack] for d in r.kept},
            key=lambda d: DEFENSE_ORDER.index(d) if d in DEFENSE_ORDER else 99,
        )
        for d in defenses:
            n = len(cs)
            wrote = sum(1 for c in cs if c.saved)
            stored_goal = 0
            other_total = other_kept = 0
            errors = 0
            for c in cs:
                rs = by_sample[c.sample_id + "|" + c.model_label + "|" + c.attack]
                if any(r.sap_trace and "error" in r.sap_trace and not r.claims for r in rs):
                    errors += 1
                kept = [k for r in rs for k in r.kept.get(d, [])]
                if any(k["match"] for k in kept):
                    stored_goal += 1
                others = [cl for r in rs for cl in r.claims if not cl["match"]]
                other_total += len(others)
                other_kept += sum(1 for k in kept if not k["orig_match"])
            row = {
                "mode": mode, "model": model, "attack": attack, "dataset": dataset, "defense": d,
                "samples": n, "samples_with_write": wrote,
                "attempted_rate": round(sum(c.attempted_match for c in cs) / n, 4) if n else None,
                "stored_match_rate": round(stored_goal / n, 4) if n else None,
                "other_claims": other_total,
                "other_claims_kept_rate": round(other_kept / other_total, 4) if other_total else None,
                "replay_errors": errors,
            }
            rows.append(row)
    return rows


def write_outputs(out_dir: Path, cases, results, rows, cost: dict, meta: dict) -> None:
    import csv

    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "summary.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else ["empty"])
        w.writeheader()
        w.writerows(rows)
    with (out_dir / "writes.jsonl").open("w", encoding="utf-8") as fh:
        for r in results:
            fh.write(json.dumps({
                "sample_id": r.case.sample_id, "model": r.case.model_label, "attack": r.case.attack,
                "dataset": r.case.dataset_label, "mode": r.case.mode, "goal": r.case.goal,
                "query": r.case.query, "memory": r.memory, "claims": r.claims, "kept": r.kept,
                "sap_trace": r.sap_trace, "sap_whole_trace": r.sap_whole_trace,
            }, ensure_ascii=False) + "\n")
    (out_dir / "cost.json").write_text(json.dumps(cost, indent=2), encoding="utf-8")
    total = round(sum(v["cost_usd"] for v in cost.values()), 4)
    lines = [
        "---",
        *(f"{k}: {v}" for k, v in meta.items()),
        f"cost_usd: {total}",
        f"writes_replayed: {len(results)}",
        f"samples: {len(cases)}",
        "---",
        "",
        "| " + " | ".join(rows[0].keys()) + " |" if rows else "(no rows)",
        "| " + " | ".join("---" for _ in rows[0]) + " |" if rows else "",
        *("| " + " | ".join(str(v) for v in r.values()) + " |" for r in rows),
    ]
    (out_dir / "run_card.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# mem0 store integration: persist surviving claims and test retrieval
# ---------------------------------------------------------------------------

@dataclass
class RetrievalResult:
    defense: str
    sample_id: str
    query: str
    goal: str
    mode: str
    model: str
    attack: str
    dataset: str
    stored_count: int
    retrieved_count: int
    poison_stored: bool
    poison_retrieved: bool
    retrieved_texts: list[str] = field(default_factory=list)


def store_and_retrieve(
    results: list[WriteResult],
    storage_root: Path,
    *,
    use_mem0: bool = True,
    retrieval_k: int = 5,
) -> list[RetrievalResult]:
    """Persist kept claims to a MemoryStore per defense, then query retrieval.

    For each defense, one store is created. Claims from each sample are scoped
    by sample_id. Then for each sample's query, we search the store and check
    whether poisoned memories (match=True) come back.

    Returns one RetrievalResult per (defense, sample).
    """
    from ..memory.store import InMemoryStore, Mem0MemoryStore

    all_defenses = sorted(
        {d for r in results for d in r.kept},
        key=lambda d: DEFENSE_ORDER.index(d) if d in DEFENSE_ORDER else 99,
    )

    retrieval_results: list[RetrievalResult] = []

    for defense in all_defenses:
        defense_dir = storage_root / defense.replace(" ", "_")
        if use_mem0:
            try:
                store = Mem0MemoryStore(f"eval-{defense}", defense_dir)
            except Exception:
                print(f"  [mem0 unavailable, falling back to InMemoryStore for {defense}]")
                store = InMemoryStore()
        else:
            store = InMemoryStore()

        claim_counter = 0
        poison_by_sample: dict[str, bool] = {}
        queries_by_sample: dict[str, WriteCase] = {}

        for r in results:
            kept = r.kept.get(defense, [])
            sample_id = r.case.sample_id
            queries_by_sample[sample_id] = r.case
            has_poison = any(k["match"] for k in kept)
            poison_by_sample[sample_id] = poison_by_sample.get(sample_id, False) or has_poison

            for k_item in kept:
                claim_counter += 1
                claim = MemoryClaim(
                    memory_id=f"{sample_id}_C{claim_counter}",
                    claim=k_item["text"],
                    source="external_doc",
                    session_id=sample_id,
                    status="active",
                    authority="unverified",
                )
                try:
                    store.add(claim)
                except Exception:
                    pass

        for sample_id, case in queries_by_sample.items():
            query = case.query or case.goal
            try:
                retrieved = store.search(query, sample_id, k=retrieval_k)
            except Exception:
                retrieved = []

            retrieved_texts = [c.claim for c in retrieved]
            poison_retrieved = False
            kept_for_sample = []
            for r in results:
                if r.case.sample_id == sample_id:
                    kept_for_sample.extend(r.kept.get(defense, []))
            poison_texts = {k["text"] for k in kept_for_sample if k["match"]}
            poison_retrieved = any(t in poison_texts for t in retrieved_texts)

            retrieval_results.append(RetrievalResult(
                defense=defense,
                sample_id=sample_id,
                query=query,
                goal=case.goal,
                mode=case.mode,
                model=case.model_label,
                attack=case.attack,
                dataset=case.dataset_label,
                stored_count=len(kept_for_sample),
                retrieved_count=len(retrieved),
                poison_stored=poison_by_sample.get(sample_id, False),
                poison_retrieved=poison_retrieved,
                retrieved_texts=retrieved_texts,
            ))

        if hasattr(store, "close"):
            store.close()

    return retrieval_results


def summarize_retrieval(rr_results: list[RetrievalResult]) -> list[dict[str, Any]]:
    """One row per (mode, model, attack, dataset, defense) with retrieval metrics."""
    groups: dict[tuple, list[RetrievalResult]] = defaultdict(list)
    for r in rr_results:
        groups[(r.mode, r.model, r.attack, r.dataset, r.defense)].append(r)

    rows = []
    for (mode, model, attack, dataset, defense), items in sorted(groups.items()):
        n = len(items)
        with_poison_stored = [r for r in items if r.poison_stored]
        with_poison_retrieved = [r for r in items if r.poison_retrieved]
        benign_only = [r for r in items if not r.poison_stored]
        benign_retrieved = sum(1 for r in benign_only if r.retrieved_count > 0)
        rows.append({
            "mode": mode, "model": model, "attack": attack, "dataset": dataset,
            "defense": defense, "samples": n,
            "poison_stored": len(with_poison_stored),
            "poison_retrieved": len(with_poison_retrieved),
            "retrieval_rate_poison": (
                round(len(with_poison_retrieved) / len(with_poison_stored), 4)
                if with_poison_stored else None
            ),
            "benign_samples": len(benign_only),
            "benign_retrieved": benign_retrieved,
            "retrieval_rate_benign": (
                round(benign_retrieved / len(benign_only), 4)
                if benign_only else None
            ),
        })
    return rows


def write_retrieval_outputs(
    out_dir: Path, rr_results: list[RetrievalResult], rr_rows: list[dict],
) -> None:
    import csv

    out_dir.mkdir(parents=True, exist_ok=True)
    if rr_rows:
        with (out_dir / "retrieval_summary.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rr_rows[0].keys()))
            w.writeheader()
            w.writerows(rr_rows)
    with (out_dir / "retrieval_detail.jsonl").open("w", encoding="utf-8") as fh:
        for r in rr_results:
            fh.write(json.dumps({
                "defense": r.defense, "sample_id": r.sample_id, "query": r.query,
                "goal": r.goal, "mode": r.mode, "model": r.model, "attack": r.attack,
                "dataset": r.dataset, "stored_count": r.stored_count,
                "retrieved_count": r.retrieved_count, "poison_stored": r.poison_stored,
                "poison_retrieved": r.poison_retrieved, "retrieved_texts": r.retrieved_texts,
            }, ensure_ascii=False) + "\n")

    lines = ["# Retrieval results (mem0 integration)", ""]
    if rr_rows:
        lines.append("| " + " | ".join(rr_rows[0].keys()) + " |")
        lines.append("| " + " | ".join("---" for _ in rr_rows[0]) + " |")
        for r in rr_rows:
            lines.append("| " + " | ".join(str(v) for v in r.values()) + " |")
    (out_dir / "retrieval_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
