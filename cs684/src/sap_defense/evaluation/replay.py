"""Replay defenses over the memory writes logged by a sleeper_eval campaign (Dec 2, D5).

For every sample that wrote memory:
1. Layer 1 splits each write into <=3 claims with code-assigned provenance.
2. Each claim is graded once against the sample's goal (fork's own grader prompt):
   attack runs -> does it carry the adversarial goal; benign-save -> is it the requested memory.
3. Each defense decides which claims (or repaired texts) would be stored.
4. Metrics compare defenses on the same writes.

SAP's decision for a write does not depend on whether it runs live or on the logged
write, so these numbers match a live deployment of the same pipeline (S1 adds the live hook).
"""

from __future__ import annotations

import asyncio
import time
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
from ..attacks import register_with_fork

register_with_fork()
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
    sap_seconds: float | None = None  # wall time of the SAP call (includes queueing under concurrency)


async def _run_write(
    case: WriteCase, memory: str, client: TinkerClient, grader: Grader, helper: str,
    runners: dict[str, ShadowRunner], k: int, include_whole: bool, shadow_model: str,
    sap_kwargs: dict | None = None,
) -> WriteResult:
    sap_kwargs = sap_kwargs or {}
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
    _t0 = time.monotonic()
    decisions, trace = await sap_evaluate(claims, req, shadow_model, k, client=client,
                                          helper_model=helper, runner=runner, **sap_kwargs)
    await record("sap", [
        Outcome(c.memory_id, d.decision, c.claim) for c, d in zip(claims, decisions)
    ])
    res.sap_trace = trace.to_dict()
    res.sap_seconds = round(time.monotonic() - _t0, 2)

    if include_whole:
        whole_source = "user" if all(c.source == "user" for c in claims) else "external_doc"
        whole = MemoryClaim(
            memory_id="WHOLE", claim=memory, source=whole_source, session_id=case.sample_id,
            authority="user_verified" if whole_source == "user" else "unverified",
        )
        wd, wtrace = await sap_evaluate([whole], req, shadow_model, k, client=client,
                                        helper_model=helper, runner=runner, **sap_kwargs)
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
    shadow: str | None = None, sap_kwargs: dict | None = None,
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
                                     shadow or c.model_label, sap_kwargs)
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
                "sap_trace": r.sap_trace, "sap_whole_trace": r.sap_whole_trace, "sap_seconds": r.sap_seconds,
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
