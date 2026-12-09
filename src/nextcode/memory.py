"""Conversation memory / session persistence."""
from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import CONFIG_DIR, HISTORY_FILE, SESSIONS_DIR


class ConversationMemory:
    """In-memory conversation history with optional session persistence."""

    def __init__(self, session_id: Optional[str] = None) -> None:
        self.session_id = session_id or uuid.uuid4().hex[:8]
        self.messages: List[Dict[str, Any]] = []

    def add_user(self, content: str) -> None:
        self.messages.append({"role": "user", "content": content})

    def add_assistant(
        self,
        content: str,
        tool_calls: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        entry: Dict[str, Any] = {"role": "assistant", "content": content}
        if tool_calls:
            entry["tool_calls"] = tool_calls
        self.messages.append(entry)

    def add_tool_result(
        self,
        tool_call_id: str,
        name: str,
        output: str,
        success: bool,
    ) -> None:
        self.messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call_id,
                "name": name,
                "content": output,
                "success": success,
            }
        )

    def to_chat_messages(self) -> List[Dict[str, Any]]:
        return list(self.messages)

    def clear(self) -> None:
        self.messages.clear()

    def save(self) -> None:
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
        path = SESSIONS_DIR / f"{self.session_id}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(
                {"session_id": self.session_id, "messages": self.messages},
                f,
                indent=2,
            )

    @classmethod
    def load(cls, session_id: str) -> "ConversationMemory":
        path = SESSIONS_DIR / f"{session_id}.json"
        mem = cls(session_id=session_id)
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            mem.messages = data.get("messages", [])
        return mem
