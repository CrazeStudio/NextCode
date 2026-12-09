"""Todo tool: plan and track multi-step work."""
from __future__ import annotations

from typing import Any, Dict

from .base import Tool, ToolResult


class TodoTool(Tool):
    name = "todo"
    description = (
        "Manage a todo list to plan and track multi-step coding work. "
        "Actions: add, list, complete, clear."
    )
    parameters = {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "description": "One of: add, list, complete, clear",
                "enum": ["add", "list", "complete", "clear"],
            },
            "content": {
                "type": "string",
                "description": "Todo text (required for 'add')",
            },
            "index": {
                "type": "integer",
                "description": "Todo index (required for 'complete')",
            },
        },
        "required": ["action"],
    }

    def __init__(self) -> None:
        self.todos: list[dict] = []

    def run(
        self,
        action: str,
        content: str | None = None,
        index: int | None = None,
    ) -> ToolResult:
        if action == "add":
            if not content:
                return ToolResult(success=False, error="content is required for 'add'")
            self.todos.append({"content": content, "done": False})
            return ToolResult(
                success=True,
                output=f"Added todo #{len(self.todos) - 1}: {content}",
            )
        if action == "list":
            if not self.todos:
                return ToolResult(success=True, output="No todos.")
            lines = []
            for i, todo in enumerate(self.todos):
                mark = "[x]" if todo["done"] else "[ ]"
                lines.append(f"{i:3d} {mark} {todo['content']}")
            return ToolResult(success=True, output="\n".join(lines))
        if action == "complete":
            if index is None or not (0 <= index < len(self.todos)):
                return ToolResult(success=False, error="Invalid todo index")
            self.todos[index]["done"] = True
            return ToolResult(
                success=True,
                output=f"Marked todo #{index} complete: {self.todos[index]['content']}",
            )
        if action == "clear":
            self.todos.clear()
            return ToolResult(success=True, output="Todo list cleared.")
        return ToolResult(success=False, error=f"Unknown action: {action}")
