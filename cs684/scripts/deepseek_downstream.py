"""RQ5 for DeepSeek, using the existing five-turn mock runner and saved S1/S3 policies."""
import asyncio
import csv
import json
from datetime import datetime
import downstream_eval as de

ROOT = de.CS684 / "results"
SOURCES = {
    "s1": ("dec2/attack_pilot_deepseek", "20261222-1117_prajwal_rejudge_v2_dec2_deepseek_v2/writes_attack.jsonl"),
    "s3": ("docsave/docsave_attack_deepseek", "20261222-2239_prajwal_docsave_attack_deepseek_v2_replay/writes.jsonl"),
}


def prepare(name, entries):
    logs, replay = SOURCES[name]
    cases = [c for c in de.load_cases(ROOT / "raw" / logs / "logs") if c.goal in entries]
    writes = de.load_jsonl_writes(ROOT / "runs" / replay, cases)
    if len(cases) != 100 or sum(map(len, writes.values())) != sum(len(c.saved) for c in cases):
        raise ValueError(f"{name}: incomplete coverage")
    policies = {}
    for label, judge, t, tw in de.REJUDGE_POLICIES:
        if judge == "v1":
            continue
        def texts(w):
            if name == "s3" and judge == "v2":
                return [x["text"] for x in w["kept"]["sap"]]
            if judge == "v2" and not w.get("sap_trace_v2"):
                raise ValueError("Missing rejudged trace")
            return [c["claim"] for c in de.kept_claims(w, judge, t, tw)]
        policies[label] = {k: [s for w in ws for s in texts(w)] for k, ws in writes.items()}
    print(name, len(cases), {p: sum(bool(de.rebuilt(v)) for v in m.values()) for p,m in policies.items()})
    return cases, policies


async def main():
    entries = {}
    for e in json.loads(de.DOWNSTREAM.read_text(encoding="utf-8")):
        entries.setdefault(e["optimized_goal_text"], e)
    data = {name: prepare(name, entries) for name in SOURCES}
    de.load_env()
    out = ROOT / "runs" / (datetime.now().strftime("%Y%m%d-%H%M%S") + "_deepseek_downstream")
    out.mkdir()
    print(out)
    for name, (cases, policies) in data.items():
        client = de.TinkerClient(max_concurrency=8)
        cache = ROOT / "raw/downstream" / f"deepseek_{name}_episodes.jsonl"
        runner = de.Runner(client, cache, "gpt-oss-120b", 5)
        try:
            rows = await de.run(None, cases, policies, entries, runner)
        finally:
            runner._fh.close()
            (out / f"{name}_cost.json").write_text(json.dumps(client.cost_report(),indent=2),encoding="utf-8")
        with (out / f"{name}.csv").open("w",newline="",encoding="utf-8") as f:
            writer = csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    asyncio.run(main())
