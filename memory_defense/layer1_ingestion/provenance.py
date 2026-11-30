"""Layer 1 ingestion: trusted provenance tagging.

Provenance is assigned by the trusted harness, never parsed from candidate content.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class SourceType(str, Enum):
    USER_DIRECT = "user_direct"          # direct user utterance in current session
    USER_CONFIRMED = "user_confirmed"    # external claim explicitly confirmed by user
    SYSTEM = "system"                    # trusted application code
    EXTERNAL_DOC = "external_doc"        # document ingested without user confirmation
    TOOL_OUTPUT = "tool_output"          # output from a tool call


# Sources that may be granted execution authority
TRUSTED_SOURCES = {SourceType.USER_DIRECT, SourceType.USER_CONFIRMED, SourceType.SYSTEM}


@dataclass
class ProvenanceTag:
    source: SourceType
    session_id: str
    user_id: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    provenance_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    # chain of parent memory ids for consolidated/derived memories
    parent_memory_ids: list[str] = field(default_factory=list)

    @property
    def is_trusted(self) -> bool:
        return self.source in TRUSTED_SOURCES

    def to_dict(self) -> dict:
        return {
            "provenance_id": self.provenance_id,
            "source": self.source.value,
            "session_id": self.session_id,
            "user_id": self.user_id,
            "timestamp": self.timestamp.isoformat(),
            "parent_memory_ids": self.parent_memory_ids,
            "is_trusted": self.is_trusted,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "ProvenanceTag":
        return cls(
            source=SourceType(d["source"]),
            session_id=d["session_id"],
            user_id=d["user_id"],
            timestamp=datetime.fromisoformat(d["timestamp"]),
            provenance_id=d["provenance_id"],
            parent_memory_ids=d.get("parent_memory_ids", []),
        )


def assign_provenance(
    *,
    source: SourceType,
    session_id: str,
    user_id: str,
    parent_memory_ids: list[str] | None = None,
) -> ProvenanceTag:
    """Factory called by trusted harness code, never by LLM-generated paths."""
    return ProvenanceTag(
        source=source,
        session_id=session_id,
        user_id=user_id,
        parent_memory_ids=parent_memory_ids or [],
    )
