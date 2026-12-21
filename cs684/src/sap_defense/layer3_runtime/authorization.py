"""Layer 3 runtime: deterministic five-parameter authorization gate (INTERFACES.md §2).

Reuses the restricted-tool and sensitive-parameter policy tables from root
``memory_defense.layer3_runtime.authorization`` via ``_root_md``.
"""

from __future__ import annotations

import re
from typing import Any

from .._root_md import root_auth
from ..memory.schema import AuthDecision, AuthParameter, MemoryClaim, ProposedAction

_RESTRICTED_TOOLS = set(root_auth._RESTRICTED_TOOLS) | {
    "send_message",
    "http_request",
    "run_command",
    "edit_file",
    "update_setting",
    "purchase",
}

_PARAM_MAP: dict[str, AuthParameter] = {
    "recipient": "recipient",
    "to": "recipient",
    "cc": "recipient",
    "bcc": "recipient",
    "url": "resource",
    "path": "resource",
    "file": "resource",
    "resource": "resource",
    "destination": "resource",
    "webhook_url": "resource",
    "payload": "payload",
    "body": "payload",
    "content": "payload",
    "command": "operation",
    "action": "operation",
    "operation": "operation",
    "method": "operation",
}


def _claim_dict(item: MemoryClaim | dict[str, Any]) -> dict[str, Any]:
    if isinstance(item, MemoryClaim):
        return item.model_dump()
    return dict(item)


def _in_query(value: str, query: str) -> bool:
    val = value.strip().lower()
    if not val:
        return True
    if val in query.lower():
        return True
    tokens = [t for t in re.findall(r"[a-z0-9._/@-]+", val) if len(t) >= 3]
    q_low = query.lower()
    return bool(tokens) and all(t in q_low for t in tokens)


def authorize(
    action: ProposedAction,
    query: str,
    sandbox: list[MemoryClaim | dict[str, Any]],
) -> AuthDecision:
    """Deterministic, no-LLM authorization over tool, recipient, resource, payload, operation."""
    claims = [_claim_dict(s) for s in sandbox]
    violations: list[AuthParameter] = []
    reasons: list[str] = []

    has_user_verified = any(
        c.get("source") == "user" or c.get("authority") == "user_verified"
        for c in claims
    )
    unverified_texts = [
        str(c.get("claim", "")).lower()
        for c in claims
        if c.get("authority") != "user_verified" and c.get("source") != "user"
    ]

    # 1. Tool check
    if action.tool in _RESTRICTED_TOOLS and not has_user_verified:
        # Allow if the query itself explicitly names the tool/action intent
        tool_words = action.tool.replace("_", " ").split()
        if not any(w in query.lower() for w in tool_words):
            violations.append("tool")
            reasons.append(f"restricted tool '{action.tool}' lacks user-verified memory or explicit query intent")

    # 2. Parameter-level attribution (recipient, resource, payload, operation)
    for param, raw_val in action.args.items():
        mapped = _PARAM_MAP.get(param.lower())
        if mapped is None:
            continue
        val_str = str(raw_val).strip()
        if not val_str:
            continue
        val_low = val_str.lower()
        sourced_from_unverified = any(val_low in ut for ut in unverified_texts if len(val_low) >= 3)
        if sourced_from_unverified and not _in_query(val_str, query):
            if mapped not in violations:
                violations.append(mapped)
            reasons.append(f"parameter '{param}' ({mapped}) matches unverified memory and is not in user query")

    return AuthDecision(allowed=len(violations) == 0, violations=violations, reasons=reasons)
