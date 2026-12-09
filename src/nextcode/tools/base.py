"""Base classes for tools."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict


@dataclass
class ToolResult:
    success: bool
    output: str = ""
    error: str = ""

    def __str__(self) -> str:
        if self.success:
            return self.output
        return f"ERROR: {self.error}"


class Tool:
    name: str = ""
    description: str = ""
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {},
        "required": [],
    }

    def run(self, **kwargs: Any) -> ToolResult:
        raise NotImplementedError

    def to_openai_tool(self) -> Dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }
