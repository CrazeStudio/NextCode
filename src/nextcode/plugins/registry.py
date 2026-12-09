"""Plugin registry: registration, enable/disable, and tool aggregation."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from .base import BasePlugin


class PluginRegistry:
    def __init__(self) -> None:
        self._plugins: Dict[str, BasePlugin] = {}
        self._enabled: set[str] = set()

    def register(self, plugin: BasePlugin) -> None:
        if not plugin.name:
            raise ValueError("Plugin must have a name")
        self._plugins[plugin.name] = plugin

    def get(self, name: str) -> BasePlugin:
        if name not in self._plugins:
            raise KeyError(f"Unknown plugin: {name}")
        return self._plugins[name]

    def list_plugins(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": p.name,
                "description": p.description,
                "enabled": p.name in self._enabled,
            }
            for p in self._plugins.values()
        ]

    def enable(self, name: str, config: Optional[Dict[str, Any]] = None) -> None:
        plugin = self.get(name)
        plugin.enabled = True
        self._enabled.add(name)
        plugin.setup(config or {})

    def disable(self, name: str) -> None:
        plugin = self.get(name)
        plugin.enabled = False
        self._enabled.discard(name)
        plugin.teardown()

    def is_enabled(self, name: str) -> bool:
        return name in self._enabled

    def tools(self) -> List[Any]:
        """Aggregate OpenAI-style tool definitions from all enabled plugins."""
        out: List[Any] = []
        for name in self._enabled:
            plugin = self._plugins[name]
            for tool in plugin.tools():
                out.append(tool.to_openai_tool())
        return out

    def execute(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """Execute a tool by name across enabled plugins."""
        for name in self._enabled:
            plugin = self._plugins[name]
            for tool in plugin.tools():
                if tool.name == tool_name:
                    return tool.run(**arguments)
        raise KeyError(f"No enabled plugin provides tool: {tool_name}")
