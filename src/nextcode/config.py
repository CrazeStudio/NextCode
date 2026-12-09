"""Configuration management for NextCode."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict

APP_NAME = "nextcode"
CONFIG_DIR = Path.home() / f".{APP_NAME}"
CONFIG_FILE = CONFIG_DIR / "config.json"
HISTORY_FILE = CONFIG_DIR / "history.json"
SESSIONS_DIR = CONFIG_DIR / "sessions"

DEFAULT_CONFIG: Dict[str, Any] = {
    "provider": "nvidia",
    "model": "nvidia/llama-3.1-nemotron-70b-instruct",
    "api_key": "",
    "base_url": "",
    "temperature": 0.2,
    "max_tokens": 4096,
    "top_p": 1.0,
    "system_prompt": "",
    "workdir": str(Path.cwd()),
    "shell_timeout": 120,
    "max_tool_steps": 25,
    "max_file_read_bytes": 200_000,
    "stream": False,
    "plugins": {
        "github_mcp": {
            "enabled": False,
            "token": "",
        },
    },
}

PROVIDER_DEFAULTS: Dict[str, Dict[str, str]] = {
    "nvidia": {
        "base_url": "https://integrate.api.nvidia.com/v1",
        "model": "nvidia/llama-3.1-nemotron-70b-instruct",
    },
    "openrouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "model": "openrouter/auto",
    },
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4o-mini",
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "model": "gemini-1.5-pro",
    },
}


def load_config() -> Dict[str, Any]:
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            if isinstance(cfg, dict):
                for key, value in DEFAULT_CONFIG.items():
                    cfg.setdefault(key, value)
                return cfg
        except (json.JSONDecodeError, OSError):
            pass
    return dict(DEFAULT_CONFIG)


def save_config(cfg: Dict[str, Any]) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


def get_api_key(cfg: Dict[str, Any]) -> str:
    return cfg.get("api_key") or os.environ.get("NEXTCODE_API_KEY", "")


def provider_defaults(provider: str) -> Dict[str, str]:
    return PROVIDER_DEFAULTS.get(provider, {})


def get_plugin_config(cfg: Dict[str, Any], name: str) -> Dict[str, Any]:
    return cfg.get("plugins", {}).get(name, {})


def set_plugin_config(
    cfg: Dict[str, Any], name: str, key: str, value: Any
) -> Dict[str, Any]:
    cfg.setdefault("plugins", {})
    cfg["plugins"].setdefault(name, {})
    cfg["plugins"][name][key] = value
    return cfg
