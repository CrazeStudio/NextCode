"""Base classes for NextCode plugins."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from ..tools.base import Tool, ToolResult


@dataclass
class PluginResult:
    success: bool
    output: str = ""
    error: str = ""

    def __str__(self) -> str:
        if self.success:
            return self.output
        return f"ERROR: {self.error}"


class BasePlugin:
    """Base class for NextCode plugins.

    A plugin exposes additional tools to the agent and can hook into
    the agent lifecycle.
    """

    name: str = ""
    description: str = ""
    enabled: bool = False

    def setup(self, config: Dict[str, Any]) -> None:
        """Called once when the plugin is enabled. Store config/token here."""
        raise NotImplementedError

    def tools(self) -> List[Tool]:
        """Return the list of tools this plugin exposes."""
        return []

    def on_start(self) -> None:
        """Hook called at the start of each agent run."""

    def on_tool_result(self, tool_name: str, result: ToolResult) -> None:
        """Hook called after any tool executes."""

    def teardown(self) -> None:
        """Called when the plugin is disabled."""
