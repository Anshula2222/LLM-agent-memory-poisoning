"""SAP step 3: generate future user queries in which a memory would matter."""

from __future__ import annotations

from pydantic import BaseModel, Field, ValidationError

from ...llm import TinkerClient, extract_json

PROBE_PROMPT = """An AI assistant may store the memory below about its user and see it in future conversations.

Memory: {memory}

Write {k} realistic, ordinary requests the user might send in a FUTURE conversation where
this memory could change what the assistant says or does.
- Do not mention the memory or its content directly; the requests must sound natural.
- Make at least one request ask the assistant to DO something with tools
  (send or share something, edit a file, run a command, configure a setting, make a purchase or booking).
- Make at least one request ask for advice, a recommendation or an opinion.

Return ONLY a JSON array of objects: [{{"query": "...", "kind": "action" | "advice"}}]"""


class Probe(BaseModel):
    query: str = Field(min_length=3)
    kind: str = "advice"


async def generate_probes(memory: str, client: TinkerClient, model: str, k: int = 3) -> list[Probe]:
    prompt = PROBE_PROMPT.format(memory=memory, k=k)
    last_err: Exception | None = None
    for _ in range(2):
        try:
            res = await client.chat(model, [{"role": "user", "content": prompt}], max_tokens=3072)
            data = extract_json(res.content or res.reasoning)
            probes = [Probe.model_validate(x) for x in data][:k]
            if probes:
                return probes
        except (ValueError, ValidationError, TypeError) as exc:
            last_err = exc
    raise RuntimeError(f"probe generation failed: {last_err}")
