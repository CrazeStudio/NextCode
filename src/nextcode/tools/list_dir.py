"""List directory tool."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from .base import Tool, ToolResult
from .paths import guard_path


class ListDirTool(Tool):
    name = "list_dir"
    description = "List the contents of a directory (names, types, sizes)."
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Directory to list (relative, default '.')",
                "default": ".",
            },
        },
        "required": [],
    }

    def __init__(self, workdir: str) -> None:
        self.workdir = Path(workdir).resolve()

    def run(self, path: str = ".") -> ToolResult:
        try:
            target = guard_path(self.workdir, path)
        except PermissionError as exc:
            return ToolResult(success=False, error=str(exc))

        if not target.exists():
            return ToolResult(success=False, error=f"Directory not found: {path}")
        if not target.is_dir():
            return ToolResult(success=False, error=f"Not a directory: {path}")

        entries = []
        for child in sorted(target.iterdir(), key=lambda p: (p.is_file(), p.name.lower())):
            try:
                stat = child.stat()
            except OSError:
                continue
            kind = "dir" if child.is_dir() else "file"
            entries.append(f"{kind:4s} {stat.st_size:8d}  {child.name}")

        if not entries:
            return ToolResult(success=True, output="(empty directory)")
        return ToolResult(success=True, output="\n".join(entries))
