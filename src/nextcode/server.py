"""NextCode web chat server (FastAPI)."""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .agent import Agent
from .cli import build_provider, build_registry
from .config import load_config
from .conversation_manager import ConversationManager
from .memory import ConversationMemory
from .providers import BaseProvider
from .tools.registry import ToolRegistry

app = FastAPI(title="NextCode Chat", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = Path(__file__).parent / "web" / "static"
conv_manager = ConversationManager()

_agent_sessions: dict[str, Agent] = {}


class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    provider: Optional[str] = None
    model: Optional[str] = None


class ChatResponse(BaseModel):
    conversation_id: str
    response: str


class ConversationItem(BaseModel):
    id: str
    title: str
    created_at: float
    updated_at: float


def _get_or_create_agent(
    conversation_id: str, provider_name: Optional[str] = None, model: Optional[str] = None
) -> Agent:
    if conversation_id in _agent_sessions:
        agent = _agent_sessions[conversation_id]
        if provider_name or model:
            cfg = load_config()
            if provider_name:
                cfg["provider"] = provider_name
            if model:
                cfg["model"] = model
            agent.provider = build_provider(agent.provider.name if not provider_name else provider_name, cfg)
            if model:
                agent.provider.model = model
        return agent

    cfg = load_config()
    if provider_name:
        cfg["provider"] = provider_name
    if model:
        cfg["model"] = model

    provider = build_provider(cfg["provider"], cfg)
    registry = build_registry(cfg["workdir"])
    memory = ConversationMemory()

    conv = conv_manager.get_conversation(conversation_id)
    if conv and conv.get("messages"):
        for m in conv["messages"]:
            if m["role"] == "user":
                memory.add_user(m["content"])
            elif m["role"] == "assistant":
                memory.add_assistant(m["content"], tool_calls=None)

    agent = Agent(provider, registry, cfg, memory)
    _agent_sessions[conversation_id] = agent
    return agent


@app.get("/api/conversations", response_model=list[ConversationItem])
def list_conversations() -> list[dict[str, Any]]:
    return conv_manager.list_conversations()


@app.post("/api/conversations")
def create_conversation() -> dict[str, str]:
    conv_id = conv_manager.create_conversation()
    return {"conversation_id": conv_id}


@app.get("/api/conversations/{conv_id}")
def get_conversation(conv_id: str) -> dict[str, Any]:
    conv = conv_manager.get_conversation(conv_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv


@app.delete("/api/conversations/{conv_id}")
def delete_conversation(conv_id: str) -> dict[str, str]:
    conv_manager.delete_conversation(conv_id)
    _agent_sessions.pop(conv_id, None)
    return {"status": "deleted"}


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    conv_id = req.conversation_id or conv_manager.create_conversation()

    if not conv_manager.get_conversation(conv_id):
        conv_manager.create_conversation()

    conv_manager.add_message(conv_id, "user", req.message)

    agent = _get_or_create_agent(conv_id, req.provider, req.model)

    before = len(agent.memory.messages)
    agent.run(req.message)
    after = len(agent.memory.messages)

    response_text = ""
    if after > before:
        last = agent.memory.messages[-1]
        if last.get("role") == "assistant":
            response_text = str(last.get("content", ""))

    if response_text:
        conv_manager.add_message(conv_id, "assistant", response_text)

    return ChatResponse(conversation_id=conv_id, response=response_text)


@app.post("/api/cleanup")
def cleanup() -> dict[str, int]:
    removed = conv_manager.cleanup_old_conversations()
    return {"removed": removed}


app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
