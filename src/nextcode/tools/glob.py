"""Glob tool: find files matching a pattern."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from .base import Tool, ToolResult
from .paths import guard_path


class GlobTool(Tool):
    name = "glob"
    description = "Find files matching a glob pattern under the working directory."
    parameters = {
        "type": "object",
        "properties": {
            "pattern": {
                "type": "string",
                "description": "Glob pattern (e.g. 'src/**/*.py')",
            },
            "path": {
                "type": "string",
                "description": "Base directory (relative, default '.')",
                "default": ".",
            },
        },
        "required": ["pattern"],
    }

    def __init__(self, workdir: str) -> None:
        self.workdir = Path(workdir).resolve()

    def run(self, pattern: str, path: str = ".") -> ToolResult:
        try:
            root = guard_path(self.workdir, path)
        except PermissionError as exc:
            return ToolResult(success=False, error=str(exc))

        if not root.exists():
            return ToolResult(success=False, error=f"Directory not found: {path}")

        matches = [str(p.relative_to(self.workdir)) for p in root.glob(pattern)]
        matches.sort()
        if not matches:
            return ToolResult(success=True, output="No files found.")
        return ToolResult(success=True, output="\n".join(matches))
