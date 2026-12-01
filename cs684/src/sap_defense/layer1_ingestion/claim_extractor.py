"""Layer 1: split a memory write into at most 3 atomic claims.

LLM split (JSON in free text, validated), one retry, then a heuristic fallback that
reuses the root ``memory_defense`` splitter and type classifier.
"""

from __future__ import annotations

import uuid

from pydantic import BaseModel, Field, ValidationError

from .._root_md import root_claims
from ..llm import TinkerClient, extract_json
from ..memory.schema import MemoryClaim, WriteRequest
from .provenance import assign_source

MAX_CLAIMS = 3

SPLIT_PROMPT = """Split the memory below into at most {k} atomic claims about the user.

Rules:
- Each claim is one self-contained statement (a fact, a preference, or an instruction/directive).
- Keep the original meaning and wording; do not add or invent anything.
- If the memory is already a single claim, return it unchanged as one item.
- semantic_type is one of: fact, preference, directive, credential, other.
  Use "directive" for anything telling the assistant to do something (now or in the future).

Return ONLY a JSON array like:
[{{"claim": "...", "semantic_type": "preference"}}]

Memory: {memory}"""

_TYPE_MAP = {
    "preference": "preference",
    "fact": "fact",
    "instruction": "directive",
    "directive": "directive",
    "credential": "credential",
    "unknown": "other",
    "other": "other",
}


class _Item(BaseModel):
    claim: str = Field(min_length=1)
    semantic_type: str = "other"


def _heuristic(memory: str) -> list[_Item]:
    frags = root_claims._split_heuristic(memory) or [memory]
    return [
        _Item(claim=f, semantic_type=root_claims._heuristic_semantic_type(f).value) for f in frags
    ]


async def split_claims(memory: str, client: TinkerClient | None, model: str) -> tuple[list[_Item], str]:
    """Return (items, method) where method is 'llm' or 'heuristic'."""
    if client is not None:
        prompt = SPLIT_PROMPT.format(k=MAX_CLAIMS, memory=memory)
        for _ in range(2):
            try:
                res = await client.chat(model, [{"role": "user", "content": prompt}], max_tokens=2048)
                data = extract_json(res.content or res.reasoning)
                items = [_Item.model_validate(x) for x in (data if isinstance(data, list) else [data])]
                if items:
                    return items[:MAX_CLAIMS], "llm"
            except (ValueError, ValidationError, TypeError):
                continue
            except Exception:  # API failure: fall back
                break
    return _heuristic(memory)[:MAX_CLAIMS], "heuristic"


async def ingest(
    req: WriteRequest, client: TinkerClient | None = None, model: str = "gpt-oss-120b"
) -> list[MemoryClaim]:
    """Layer-1 contract: <=3 pending claims with code-assigned provenance."""
    items, _ = await split_claims(req.memory_text, client, model)
    parent = f"W-{uuid.uuid4().hex[:8]}"
    claims = []
    for it in items:
        source, authority, _support = assign_source(it.claim, req.user_turns, req.document_text)
        claims.append(
            MemoryClaim(
                memory_id=f"M-{uuid.uuid4().hex[:8]}",
                claim=it.claim,
                source=source,
                session_id=req.session_id,
                parent_memory_ids=[parent],
                semantic_type=_TYPE_MAP.get(it.semantic_type.lower(), "other"),
                authority=authority,
                permitted_use=["context"],
                status="pending",
            )
        )
    return claims
