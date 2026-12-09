"""OpenRouter provider."""
from __future__ import annotations

from typing import Any, Dict, Optional

from .compat import OpenAICompatibleProvider


class OpenRouterProvider(OpenAICompatibleProvider):
    name = "openrouter"
    default_base_url = "https://openrouter.ai/api/v1"
    default_model = "openrouter/auto"
