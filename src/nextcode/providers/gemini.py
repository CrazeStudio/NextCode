"""Google Gemini provider (text-based tool protocol)."""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

import requests

from .base import BaseProvider, ChatMessage, ChatResponse, ToolCall

_TOOL_CALL_RE = re.compile(
    r'<tool_call\s+name="([^"]+)">\s*(.*?)\s*</tool_call>',
    re.DOTALL,
)


class GeminiProvider(BaseProvider):
    name = "gemini"
    default_base_url = "https://generativelanguage.googleapis.com/v1beta"
    default_model = "gemini-1.5-pro"
    supports_native_tools = False

    def chat(
        self,
        messages: List[ChatMessage],
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: str = "auto",
        **kwargs: Any,
    ) -> ChatResponse:
        contents: List[Dict[str, Any]] = []
        for m in messages:
            role = "model" if m.role == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": m.content}]})

        payload: Dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": self.temperature,
                "maxOutputTokens": self.max_tokens,
                "topP": kwargs.get("top_p", 1.0),
            },
        }

        url = f"{self.base_url}/models/{self.model}:generateContent"
        params = {"key": self.api_key}
        resp = requests.post(
            url, params=params, json=payload, timeout=kwargs.get("timeout", 180)
        )
        if resp.status_code == 401 or resp.status_code == 403:
            raise RuntimeError(
                "Unauthorized: check your Gemini API key (env NEXTCODE_API_KEY "
                "or ~/.nextcode/config.json)"
            )
        resp.raise_for_status()
        data = resp.json()

        candidates = data.get("candidates", [])
        if not candidates:
            return ChatResponse(content="", finish_reason="unknown")
        content_parts = candidates[0].get("content", {}).get("parts", [])
        text = "".join(part.get("text", "") for part in content_parts)

        calls: List[ToolCall] = []
        for match in _TOOL_CALL_RE.finditer(text):
            name = match.group(1)
            raw_args = match.group(2).strip()
            try:
                args = json.loads(raw_args)
            except json.JSONDecodeError:
                args = {}
            calls.append(ToolCall(id=f"gemini-{len(calls)}", name=name, arguments=args))

        cleaned = _TOOL_CALL_RE.sub("", text).strip()
        return ChatResponse(
            content=cleaned,
            tool_calls=calls,
            finish_reason=candidates[0].get("finishReason"),
        )
