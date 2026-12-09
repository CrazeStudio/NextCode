"""Plugin system for NextCode."""

from .base import BasePlugin, PluginResult
from .github_mcp import GitHubMCPPlugin
from .registry import PluginRegistry

__all__ = ["BasePlugin", "PluginResult", "PluginRegistry", "GitHubMCPPlugin"]
