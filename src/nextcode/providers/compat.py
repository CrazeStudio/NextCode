"""OpenAI-compatible chat providers (NVIDIA, OpenRouter, OpenAI)."""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

import requests

from .base import BaseProvider, ChatMessage, ChatResponse, ToolCall


class OpenAICompatibleProvider(BaseProvider):
    supports_native_tools = True

    def chat(
        self,
        messages: List[ChatMessage],
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: str = "auto",
        **kwargs: Any,
    ) -> ChatResponse:
        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": m.role, "content": m.content} for m in messages
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "top_p": kwargs.get("top_p", 1.0),
            "stream": False,
        }
        if tools and self.supports_native_tools:
            payload["tools"] = tools
            payload["tool_choice"] = tool_choice

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        if self.name == "openrouter":
            headers["HTTP-Referer"] = "https://github.com/CrazeStudio/NextCode"
            headers["X-Title"] = "NextCode"

        resp = requests.post(
            f"{self.base_url}/chat/completions",
            json=payload,
            headers=headers,
            timeout=kwargs.get("timeout", 180),
        )
        if resp.status_code == 401:
            raise RuntimeError(
                "Unauthorized: check your API key for provider "
                f"'{self.name}' (env NEXTCODE_API_KEY or ~/.nextcode/config.json)"
            )
        resp.raise_for_status()
        data = resp.json()

        choice = data["choices"][0]
        msg = choice.get("message", {}) or {}
        content = msg.get("content") or ""

        calls: List[ToolCall] = []
        for tc in msg.get("tool_calls") or []:
            fn = tc.get("function", {}) or {}
            raw_args = fn.get("arguments", "{}") or "{}"
            try:
                args = json.loads(raw_args)
            except json.JSONDecodeError:
                args = {}
            calls.append(
                ToolCall(
                    id=tc.get("id", ""),
                    name=fn.get("name", ""),
                    arguments=args,
                )
            )

        return ChatResponse(
            content=content,
            tool_calls=calls,
            finish_reason=choice.get("finish_reason"),
        )
