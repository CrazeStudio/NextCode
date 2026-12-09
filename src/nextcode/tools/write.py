"""Write tool: create or overwrite files."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from .base import Tool, ToolResult
from .paths import guard_path


class WriteTool(Tool):
    name = "write"
    description = (
        "Create or overwrite a file. Parent directories are created "
        "automatically if they do not exist."
    )
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Path to the file relative to the working directory",
            },
            "content": {
                "type": "string",
                "description": "Full file content to write",
            },
        },
        "required": ["path", "content"],
    }

    def __init__(self, workdir: str) -> None:
        self.workdir = Path(workdir).resolve()

    def run(self, path: str, content: str) -> ToolResult:
        try:
            target = guard_path(self.workdir, path)
        except PermissionError as exc:
            return ToolResult(success=False, error=str(exc))

        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        except OSError as exc:
            return ToolResult(success=False, error=f"Failed to write {path}: {exc}")

        return ToolResult(
            success=True,
            output=f"Wrote {len(content.encode('utf-8'))} bytes to {path}",
        )
