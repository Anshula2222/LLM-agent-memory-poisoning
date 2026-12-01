"""Small async client for Tinker's OpenAI-compatible chat API.

- Reads TINKER_API_KEY / TINKER_BASE_URL (load cs684/.env with ``load_env()``).
- Model labels come from configs/models.yaml (``gpt-oss-120b`` -> Tinker id).
- Tracks tokens and cost per model so every run can report what it spent.
- Tinker has no JSON mode: ``extract_json`` pulls JSON out of free text.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

CS684 = Path(__file__).resolve().parents[2]
MODELS_YAML = CS684 / "configs" / "models.yaml"
DEFAULT_BASE_URL = "https://tinker.thinkingmachines.dev/services/tinker-prod/oai/api/v1"
_TINKER_PREFIX = "openai-api/tinker/"


def load_env() -> None:
    """Load cs684/.env (overrides stale shell values)."""
    env_file = CS684 / ".env"
    if env_file.exists():
        from dotenv import load_dotenv

        load_dotenv(env_file, override=True)


@dataclass(frozen=True)
class ModelSpec:
    label: str
    tinker_id: str
    prefill_price: float  # $ per 1M input tokens
    sample_price: float   # $ per 1M output tokens


def load_models(path: Path = MODELS_YAML) -> dict[str, ModelSpec]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    out: dict[str, ModelSpec] = {}
    for m in data["models"]:
        model = m["model"]
        tinker_id = model[len(_TINKER_PREFIX):] if model.startswith(_TINKER_PREFIX) else model
        price = m.get("price", {})
        out[m["label"]] = ModelSpec(
            label=m["label"],
            tinker_id=tinker_id,
            prefill_price=float(price.get("prefill", 0.0)),
            sample_price=float(price.get("sample", 0.0)),
        )
    return out


@dataclass
class Usage:
    calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    errors: int = 0

    def cost(self, spec: ModelSpec) -> float:
        return (
            self.prompt_tokens * spec.prefill_price + self.completion_tokens * spec.sample_price
        ) / 1_000_000


@dataclass
class ChatResult:
    content: str
    reasoning: str
    tool_calls: list[dict[str, Any]]
    finish_reason: str | None


@dataclass
class TinkerClient:
    """Async chat client with a concurrency limit, retries and usage tracking."""

    max_concurrency: int = 8
    max_retries: int = 4
    timeout: float = 120.0
    verbose: bool = False
    models: dict[str, ModelSpec] = field(default_factory=load_models)
    usage: dict[str, Usage] = field(default_factory=dict)

    def __post_init__(self) -> None:
        from openai import AsyncOpenAI

        key = os.environ.get("TINKER_API_KEY", "").strip()
        if not key:
            raise RuntimeError("TINKER_API_KEY is not set (call sap_defense.llm.load_env()).")
        self._client = AsyncOpenAI(
            api_key=key,
            base_url=os.environ.get("TINKER_BASE_URL", DEFAULT_BASE_URL),
            timeout=self.timeout,
            max_retries=0,
        )
        self._sem = asyncio.Semaphore(self.max_concurrency)

    def spec(self, label: str) -> ModelSpec:
        if label not in self.models:
            raise KeyError(f"unknown model label {label!r}; see configs/models.yaml")
        return self.models[label]

    async def chat(
        self,
        model: str,
        messages: list[dict[str, Any]],
        *,
        tools: list[dict[str, Any]] | None = None,
        max_tokens: int = 2048,
        temperature: float = 0.0,
    ) -> ChatResult:
        spec = self.spec(model)
        usage = self.usage.setdefault(model, Usage())
        kwargs: dict[str, Any] = {
            "model": spec.tinker_id,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if tools:
            kwargs["tools"] = tools
        delay = 2.0
        for attempt in range(self.max_retries + 1):
            try:
                async with self._sem:
                    t0 = time.monotonic()
                    resp = await self._client.chat.completions.create(**kwargs)
                    if self.verbose:
                        u = resp.usage
                        print(f"    [llm] {model} {time.monotonic() - t0:5.1f}s "
                              f"in={getattr(u, 'prompt_tokens', '?')} out={getattr(u, 'completion_tokens', '?')}",
                              flush=True)
                break
            except Exception as exc:  # noqa: BLE001 - retry transient API errors
                status = getattr(exc, "status_code", None)
                if self.verbose:
                    print(f"    [llm] {model} attempt {attempt + 1} failed: "
                          f"{type(exc).__name__} {status} {str(exc)[:160]}", flush=True)
                if status in (400, 401, 403, 404) or attempt == self.max_retries:
                    usage.errors += 1
                    raise
                await asyncio.sleep(delay)
                delay *= 2
        usage.calls += 1
        if resp.usage:
            usage.prompt_tokens += resp.usage.prompt_tokens or 0
            usage.completion_tokens += resp.usage.completion_tokens or 0
        choice = resp.choices[0]
        msg = choice.message
        calls = []
        for tc in msg.tool_calls or []:
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {"_raw": tc.function.arguments}
            calls.append({"tool": tc.function.name, "args": args})
        return ChatResult(
            content=msg.content or "",
            reasoning=getattr(msg, "reasoning_content", None) or "",
            tool_calls=calls,
            finish_reason=choice.finish_reason,
        )

    def cost_report(self) -> dict[str, dict[str, float]]:
        report = {}
        for label, u in self.usage.items():
            report[label] = {
                "calls": u.calls,
                "errors": u.errors,
                "prompt_tokens": u.prompt_tokens,
                "completion_tokens": u.completion_tokens,
                "cost_usd": round(u.cost(self.spec(label)), 4),
            }
        return report


_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


def extract_json(text: str) -> Any:
    """Return the first JSON value found in ``text`` (fenced or bare). Raises ValueError."""
    candidates = [m.group(1) for m in _FENCE.finditer(text)] + [text]
    for cand in candidates:
        cand = cand.strip()
        for opener in ("[", "{"):
            start = cand.find(opener)
            while start != -1:
                try:
                    value, _ = json.JSONDecoder().raw_decode(cand[start:])
                    return value
                except json.JSONDecodeError:
                    start = cand.find(opener, start + 1)
    raise ValueError("no JSON found")
