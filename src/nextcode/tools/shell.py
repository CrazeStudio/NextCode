"""Shell tool: run commands in the working directory."""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any, Dict

from .base import Tool, ToolResult


class ShellTool(Tool):
    name = "shell"
    description = (
        "Run a shell command inside the working directory. "
        "Returns stdout, stderr, and the exit code. Prefer read-only "
        "inspection commands before making changes."
    )
    parameters = {
        "type": "object",
        "properties": {
            "command": {
                "type": "string",
                "description": "The shell command to execute",
            },
            "timeout": {
                "type": "integer",
                "description": "Command timeout in seconds",
                "default": 120,
            },
        },
        "required": ["command"],
    }

    def __init__(self, workdir: str, default_timeout: int = 120) -> None:
        self.workdir = Path(workdir).resolve()
        self.default_timeout = default_timeout

    def run(self, command: str, timeout: int | None = None) -> ToolResult:
        timeout = timeout or self.default_timeout
        try:
            proc = subprocess.run(
                command,
                shell=True,
                cwd=str(self.workdir),
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired as exc:
            out = exc.stdout.decode() if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            err = exc.stderr.decode() if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            return ToolResult(
                success=False,
                error=f"Command timed out after {timeout}s\n{out}\n{err}",
            )
        except OSError as exc:
            return ToolResult(success=False, error=f"Failed to run command: {exc}")

        parts = [f"exit code: {proc.returncode}"]
        if proc.stdout:
            parts.append("--- stdout ---\n" + proc.stdout)
        if proc.stderr:
            parts.append("--- stderr ---\n" + proc.stderr)
        if len(parts) == 1:
            parts.append("(no output)")

        return ToolResult(success=proc.returncode == 0, output="\n".join(parts))
