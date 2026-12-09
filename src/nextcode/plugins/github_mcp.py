"""GitHub MCP plugin — exposes GitHub capabilities via a personal access token.

Provides tools for listing repositories, reading file contents, creating
issues, and searching code — all through the GitHub REST API.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import requests

from ..tools.base import Tool, ToolResult
from .base import BasePlugin, PluginResult


class GitHubMCPPlugin(BasePlugin):
    name = "github_mcp"
    description = "GitHub integration via a personal access token (REST API)."

    def __init__(self) -> None:
        self.token: Optional[str] = None
        self.base_url = "https://api.github.com"
        self.session = requests.Session()

    def setup(self, config: Dict[str, Any]) -> None:
        self.token = config.get("token") or ""
        self.base_url = config.get("base_url", "https://api.github.com")
        self.session.headers.update(
            {
                "Authorization": f"token {self.token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "NextCode/0.1.0",
            }
        )

    def tools(self) -> List[Tool]:
        return [
            GitHubListReposTool(self),
            GitHubGetFileTool(self),
            GitHubCreateIssueTool(self),
            GitHubSearchCodeTool(self),
            GitHubListRepoFilesTool(self),
        ]

    def _headers(self) -> Dict[str, str]:
        return dict(self.session.headers)

    def _request(self, method: str, path: str, **kwargs: Any) -> requests.Response:
        url = f"{self.base_url}{path}"
        return self.session.request(method, url, timeout=30, **kwargs)


class GitHubListReposTool(Tool):
    name = "github_list_repos"
    description = "List the authenticated user's GitHub repositories."
    parameters = {
        "type": "object",
        "properties": {
            "per_page": {
                "type": "integer",
                "description": "Number of results per page (max 100)",
                "default": 30,
            },
        },
        "required": [],
    }

    def __init__(self, plugin: GitHubMCPPlugin) -> None:
        self.plugin = plugin

    def run(self, per_page: int = 30) -> ToolResult:
        if not self.plugin.token:
            return ToolResult(
                success=False,
                error="GitHub token not set. Use /plugin enable github_mcp with a token.",
            )
        try:
            resp = self.plugin._request(
                "GET",
                "/user/repos",
                params={"per_page": min(per_page, 100), "sort": "updated"},
            )
            if resp.status_code == 401:
                return ToolResult(success=False, error="GitHub: Unauthorized (bad token).")
            resp.raise_for_status()
            repos = resp.json()
            lines = [
                f"{r['full_name']}  ({r.get('language') or '?'}): {r.get('description') or ''}"
                for r in repos
            ]
            return ToolResult(success=True, output="\n".join(lines) or "No repositories found.")
        except Exception as exc:
            return ToolResult(success=False, error=f"github_list_repos failed: {exc}")


class GitHubGetFileTool(Tool):
    name = "github_get_file"
    description = "Get the contents of a file from a GitHub repository."
    parameters = {
        "type": "object",
        "properties": {
            "repo": {
                "type": "string",
                "description": "Repository in owner/name form, e.g. CrazeStudio/NextCode",
            },
            "path": {
                "type": "string",
                "description": "Path to the file in the repository",
            },
            "ref": {
                "type": "string",
                "description": "Branch/tag/commit SHA (default: default branch)",
            },
        },
        "required": ["repo", "path"],
    }

    def __init__(self, plugin: GitHubMCPPlugin) -> None:
        self.plugin = plugin

    def run(self, repo: str, path: str, ref: Optional[str] = None) -> ToolResult:
        if not self.plugin.token:
            return ToolResult(success=False, error="GitHub token not set.")
        params: Dict[str, Any] = {}
        if ref:
            params["ref"] = ref
        try:
            resp = self.plugin._request("GET", f"/repos/{repo}/contents/{path}", params=params)
            if resp.status_code == 404:
                return ToolResult(success=False, error=f"File not found: {repo}/{path}")
            resp.raise_for_status()
            data = resp.json()
            import base64

            content = base64.b64decode(data.get("content", "")).decode("utf-8", errors="replace")
            size = data.get("size", len(content))
            return ToolResult(
                success=True,
                output=f"--- {repo}/{path} ({size} bytes) ---\n{content}",
            )
        except Exception as exc:
            return ToolResult(success=False, error=f"github_get_file failed: {exc}")


class GitHubCreateIssueTool(Tool):
    name = "github_create_issue"
    description = "Create an issue in a GitHub repository."
    parameters = {
        "type": "object",
        "properties": {
            "repo": {
                "type": "string",
                "description": "Repository in owner/name form",
            },
            "title": {
                "type": "string",
                "description": "Issue title",
            },
            "body": {
                "type": "string",
                "description": "Issue body",
                "default": "",
            },
        },
        "required": ["repo", "title"],
    }

    def __init__(self, plugin: GitHubMCPPlugin) -> None:
        self.plugin = plugin

    def run(self, repo: str, title: str, body: str = "") -> ToolResult:
        if not self.plugin.token:
            return ToolResult(success=False, error="GitHub token not set.")
        try:
            resp = self.plugin._request(
                "POST",
                f"/repos/{repo}/issues",
                json={"title": title, "body": body},
            )
            if resp.status_code == 401:
                return ToolResult(success=False, error="GitHub: Unauthorized (bad token).")
            resp.raise_for_status()
            data = resp.json()
            return ToolResult(
                success=True,
                output=f"Issue created: #{data['number']} — {data['html_url']}",
            )
        except Exception as exc:
            return ToolResult(success=False, error=f"github_create_issue failed: {exc}")


class GitHubSearchCodeTool(Tool):
    name = "github_search_code"
    description = "Search code across GitHub repositories."
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "GitHub code search query",
            },
            "per_page": {
                "type": "integer",
                "description": "Results per page",
                "default": 10,
            },
        },
        "required": ["query"],
    }

    def __init__(self, plugin: GitHubMCPPlugin) -> None:
        self.plugin = plugin

    def run(self, query: str, per_page: int = 10) -> ToolResult:
        if not self.plugin.token:
            return ToolResult(success=False, error="GitHub token not set.")
        try:
            resp = self.plugin._request(
                "GET",
                "/search/code",
                params={"q": query, "per_page": min(per_page, 30)},
            )
            if resp.status_code == 401:
                return ToolResult(success=False, error="GitHub: Unauthorized (bad token).")
            resp.raise_for_status()
            data = resp.json()
            items = data.get("items", [])
            lines = [
                f"{it['repository']['full_name']}/{it['path']} — {it['html_url']}"
                for it in items
            ]
            return ToolResult(
                success=True,
                output=f"{data.get('total_count', 0)} result(s):\n" + "\n".join(lines)
                if lines
                else "No results found.",
            )
        except Exception as exc:
            return ToolResult(success=False, error=f"github_search_code failed: {exc}")


class GitHubListRepoFilesTool(Tool):
    name = "github_list_repo_files"
    description = "List files in a GitHub repository (root directory)."
    parameters = {
        "type": "object",
        "properties": {
            "repo": {
                "type": "string",
                "description": "Repository in owner/name form",
            },
            "ref": {
                "type": "string",
                "description": "Branch/tag/commit SHA",
            },
        },
        "required": ["repo"],
    }

    def __init__(self, plugin: GitHubMCPPlugin) -> None:
        self.plugin = plugin

    def run(self, repo: str, ref: Optional[str] = None) -> ToolResult:
        if not self.plugin.token:
            return ToolResult(success=False, error="GitHub token not set.")
        params: Dict[str, Any] = {}
        if ref:
            params["ref"] = ref
        try:
            resp = self.plugin._request("GET", f"/repos/{repo}/contents/", params=params)
            if resp.status_code == 404:
                return ToolResult(success=False, error=f"Repository not found: {repo}")
            resp.raise_for_status()
            data = resp.json()
            lines = [f"{item['type']:6s} {item['name']}" for item in data]
            return ToolResult(success=True, output="\n".join(lines) or "(empty)")
        except Exception as exc:
            return ToolResult(success=False, error=f"github_list_repo_files failed: {exc}")
