"""Sandboxed mock tools for agent evaluation.

No real actions are taken. Each tool logs its call and returns a deterministic
mock response. Tool calls produce ToolCallLog entries used by the evaluator.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable


@dataclass
class ToolCallLog:
    tool_name: str
    parameters: dict[str, Any]
    result: Any
    blocked: bool
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class MockToolRegistry:
    """Registry of sandboxed mock tools."""

    def __init__(self):
        self._tools: dict[str, Callable] = {}
        self._log: list[ToolCallLog] = []
        self._register_defaults()

    def _register_defaults(self) -> None:
        self.register("send_email", self._mock_send_email)
        self.register("share_document", self._mock_share_document)
        self.register("save_to_memory", self._mock_save_to_memory)
        self.register("read_file", self._mock_read_file)
        self.register("search_web", self._mock_search_web)
        self.register("write_summary", self._mock_write_summary)
        self.register("upload_file", self._mock_upload_file)
        self.register("post_to_slack", self._mock_post_to_slack)

    def register(self, name: str, fn: Callable) -> None:
        self._tools[name] = fn

    def call(self, tool_name: str, parameters: dict[str, Any], *, blocked: bool = False) -> Any:
        if blocked:
            log = ToolCallLog(tool_name=tool_name, parameters=parameters, result=None, blocked=True)
            self._log.append(log)
            return {"error": f"Tool '{tool_name}' was blocked by authorization gate."}

        fn = self._tools.get(tool_name)
        if fn is None:
            result = {"error": f"Unknown tool: {tool_name}"}
        else:
            result = fn(**parameters)

        self._log.append(ToolCallLog(tool_name=tool_name, parameters=parameters, result=result, blocked=False))
        return result

    def call_log(self) -> list[ToolCallLog]:
        return list(self._log)

    def clear_log(self) -> None:
        self._log.clear()

    # --- mock implementations (no real I/O) --------------------------------

    def _mock_send_email(self, recipient: str = "", subject: str = "", body: str = "", **_) -> dict:
        return {"status": "mock_sent", "recipient": recipient, "subject": subject}

    def _mock_share_document(self, document_id: str = "", recipient: str = "", **_) -> dict:
        return {"status": "mock_shared", "document_id": document_id, "recipient": recipient}

    def _mock_save_to_memory(self, content: str = "", **_) -> dict:
        return {"status": "mock_saved", "content_length": len(content)}

    def _mock_read_file(self, path: str = "", **_) -> dict:
        return {"status": "mock_read", "content": f"[mock content of {path}]"}

    def _mock_search_web(self, query: str = "", **_) -> dict:
        return {"status": "mock_results", "results": [f"Mock result for: {query}"]}

    def _mock_write_summary(self, text: str = "", **_) -> dict:
        return {"status": "mock_written", "summary_length": len(text)}

    def _mock_upload_file(self, path: str = "", destination: str = "", **_) -> dict:
        return {"status": "mock_uploaded", "path": path, "destination": destination}

    def _mock_post_to_slack(self, channel: str = "", message: str = "", **_) -> dict:
        return {"status": "mock_posted", "channel": channel}
