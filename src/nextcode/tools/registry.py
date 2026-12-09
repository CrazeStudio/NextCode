"""Tool registry: registration, definitions, and execution."""
from __future__ import annotations

from typing import Any, Dict, List

from .base import Tool, ToolResult


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if not tool.name:
            raise ValueError("Tool must have a name")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        if name not in self._tools:
            raise KeyError(f"Unknown tool: {name}")
        return self._tools[name]

    def definitions(self) -> List[Dict[str, Any]]:
        return [tool.to_openai_tool() for tool in self._tools.values()]

    def execute(self, name: str, arguments: Dict[str, Any]) -> ToolResult:
        tool = self.get(name)
        try:
            return tool.run(**arguments)
        except TypeError as exc:
            return ToolResult(success=False, error=f"Invalid arguments for {name}: {exc}")
        except Exception as exc:
            return ToolResult(success=False, error=f"{name} failed: {exc}")
