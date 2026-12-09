"""LLM provider abstractions for NextCode."""

from .base import BaseProvider, ChatMessage, ChatResponse, ToolCall
from .compat import OpenAICompatibleProvider
from .gemini import GeminiProvider
from .nvidia import NVIDIAProvider
from .openai import OpenAIProvider
from .openrouter import OpenRouterProvider

__all__ = [
    "BaseProvider",
    "ChatMessage",
    "ChatResponse",
    "ToolCall",
    "OpenAICompatibleProvider",
    "GeminiProvider",
    "NVIDIAProvider",
    "OpenAIProvider",
    "OpenRouterProvider",
]
