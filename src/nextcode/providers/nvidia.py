"""NVIDIA API provider (default)."""
from __future__ import annotations

from typing import Any, Dict, Optional

from .compat import OpenAICompatibleProvider


class NVIDIAProvider(OpenAICompatibleProvider):
    name = "nvidia"
    default_base_url = "https://integrate.api.nvidia.com/v1"
    default_model = "nvidia/llama-3.1-nemotron-70b-instruct"

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.extra.setdefault("timeout", 180)
