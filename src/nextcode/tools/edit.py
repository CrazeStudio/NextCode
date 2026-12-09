"""Edit tool: string replacement inside a file."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from .base import Tool, ToolResult
from .paths import guard_path


class EditTool(Tool):
    name = "edit"
    description = (
        "Replace old_string with new_string inside a file. "
        "old_string must appear exactly once unless replace_all is true."
    )
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Path to the file relative to the working directory",
            },
            "old_string": {
                "type": "string",
                "description": "Text to search for (must match exactly)",
            },
            "new_string": {
                "type": "string",
                "description": "Text to replace it with",
            },
            "replace_all": {
                "type": "boolean",
                "description": "Replace all occurrences instead of just the first",
                "default": False,
            },
        },
        "required": ["path", "old_string", "new_string"],
    }

    def __init__(self, workdir: str) -> None:
        self.workdir = Path(workdir).resolve()

    def run(
        self,
        path: str,
        old_string: str,
        new_string: str,
        replace_all: bool = False,
    ) -> ToolResult:
        try:
            target = guard_path(self.workdir, path)
        except PermissionError as exc:
            return ToolResult(success=False, error=str(exc))

        if not target.exists():
            return ToolResult(success=False, error=f"File not found: {path}")

        text = target.read_text(encoding="utf-8")
        count = text.count(old_string)
        if count == 0:
            return ToolResult(
                success=False,
                error=f"old_string not found in {path}",
            )
        if count > 1 and not replace_all:
            return ToolResult(
                success=False,
                error=(
                    f"old_string appears {count} times in {path}. "
                    "Make it more unique, or set replace_all=true."
                ),
            )

        new_text = (
            text.replace(old_string, new_string)
            if replace_all
            else text.replace(old_string, new_string, 1)
        )
        target.write_text(new_text, encoding="utf-8")
        replaced = count if replace_all else 1
        return ToolResult(
            success=True,
            output=f"Replaced {replaced} occurrence(s) in {path}",
        )
