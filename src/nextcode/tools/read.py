"""Read tool: inspect files with line numbers."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from .base import Tool, ToolResult
from .paths import guard_path


class ReadTool(Tool):
    name = "read"
    description = (
        "Read a file and return its contents with line numbers. "
        "Use this to inspect source files before editing them."
    )
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Path to the file relative to the working directory",
            },
            "offset": {
                "type": "integer",
                "description": "Start line number (1-based)",
                "default": 1,
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of lines to read",
                "default": 200,
            },
        },
        "required": ["path"],
    }

    def __init__(self, workdir: str, max_bytes: int = 200_000) -> None:
        self.workdir = Path(workdir).resolve()
        self.max_bytes = max_bytes

    def run(
        self, path: str, offset: int = 1, limit: int = 200
    ) -> ToolResult:
        try:
            target = guard_path(self.workdir, path)
        except PermissionError as exc:
            return ToolResult(success=False, error=str(exc))

        if not target.exists():
            return ToolResult(success=False, error=f"File not found: {path}")
        if not target.is_file():
            return ToolResult(success=False, error=f"Not a file: {path}")

        size = target.stat().st_size
        if size > self.max_bytes:
            return ToolResult(
                success=False,
                error=(
                    f"File too large ({size} bytes). "
                    "Use offset/limit to read it in chunks."
                ),
            )

        data = target.read_bytes()
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = data.decode("latin-1")

        lines = text.splitlines()
        start = max(1, int(offset)) - 1
        end = min(len(lines), start + max(1, int(limit)))

        out = [f"{i + 1:6d}\t{lines[i]}" for i in range(start, end)]
        extra = ""
        if start > 0:
            extra = f"... ({start} line(s) before)\n"
        if end < len(lines):
            extra += f"... ({len(lines) - end} more line(s))"

        return ToolResult(success=True, output="\n".join(out) + extra)
