"""OpenAI provider."""
from __future__ import annotations

from typing import Any, Dict, Optional

from .compat import OpenAICompatibleProvider


class OpenAIProvider(OpenAICompatibleProvider):
    name = "openai"
    default_base_url = "https://api.openai.com/v1"
    default_model = "gpt-4o-mini"
