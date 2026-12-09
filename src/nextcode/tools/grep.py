"""Grep tool: search file contents with a regex."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict

from .base import Tool, ToolResult
from .paths import guard_path


class GrepTool(Tool):
    name = "grep"
    description = (
        "Search for a regex pattern across files under the working "
        "directory. Returns matching lines with file:line:content."
    )
    parameters = {
        "type": "object",
        "properties": {
            "pattern": {
                "type": "string",
                "description": "Regular expression to search for",
            },
            "path": {
                "type": "string",
                "description": "Directory to search (relative, default '.')",
                "default": ".",
            },
            "include": {
                "type": "string",
                "description": "Glob pattern to filter files (e.g. '*.py')",
            },
            "max_results": {
                "type": "integer",
                "description": "Maximum number of matches to return",
                "default": 100,
            },
        },
        "required": ["pattern"],
    }

    def __init__(self, workdir: str) -> None:
        self.workdir = Path(workdir).resolve()

    def run(
        self,
        pattern: str,
        path: str = ".",
        include: str | None = None,
        max_results: int = 100,
    ) -> ToolResult:
        try:
            root = guard_path(self.workdir, path)
        except PermissionError as exc:
            return ToolResult(success=False, error=str(exc))

        if not root.exists():
            return ToolResult(success=False, error=f"Directory not found: {path}")
        if not root.is_dir():
            return ToolResult(success=False, error=f"Not a directory: {path}")

        try:
            rx = re.compile(pattern)
        except re.error as exc:
            return ToolResult(success=False, error=f"Invalid regex: {exc}")

        matches: list[str] = []
        count = 0
        for file in sorted(root.rglob("*")):
            if count >= max_results:
                break
            if not file.is_file():
                continue
            if include and not file.match(include):
                continue
            try:
                text = file.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            rel = file.relative_to(self.workdir)
            for lineno, line in enumerate(text.splitlines(), start=1):
                if rx.search(line):
                    matches.append(f"{rel}:{lineno}:{line.rstrip()}")
                    count += 1
                    if count >= max_results:
                        break

        if not matches:
            return ToolResult(success=True, output="No matches found.")
        return ToolResult(
            success=True,
            output="\n".join(matches),
        )
