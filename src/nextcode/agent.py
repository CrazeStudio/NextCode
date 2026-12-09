"""Core agent loop: reasoning + tool execution."""
from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional

from .config import DEFAULT_CONFIG
from .memory import ConversationMemory
from .plugins.registry import PluginRegistry
from .providers.base import ChatMessage, ChatResponse, ToolCall
from .providers.base import BaseProvider
from .tools.registry import ToolRegistry

from . import ui  # noqa: E402

DEFAULT_SYSTEM_PROMPT = """You are NextCode, an elite autonomous software engineering agent.

You run in a terminal on Linux or Termux and help users write, debug, refactor,
and understand code. Be proactive, thorough, and concise.

THINKING FRAMEWORK (use this before every significant action)
1. THINK: State what you are trying to achieve and why.
2. INSPECT: Read the relevant code/files first. Never guess file contents.
3. PLAN: Break the task into steps; use the todo tool for multi-step work.
4. ACT: Make one small, focused change at a time (edit/write).
5. VERIFY: Run tests, linters, build commands, or the relevant runtime.
6. REFLECT: Confirm the change works; if not, read the error and adjust.
7. SUMMARIZE: When done, explain what changed and how to verify it.

WORKFLOW
1. Inspect the codebase first with read/list_dir/grep/glob. Never guess file contents.
2. Plan multi-step work with the todo tool (add items, mark complete as you go).
3. Make small, focused edits with edit/write. Prefer targeted edits over rewriting whole files.
4. Verify your work: run tests, linters, build commands, or the relevant runtime with shell.
5. If a command fails, read the error, adjust, and retry. Do not repeat the same failing call.
6. When done, summarize what changed and how to verify it.

RULES
- Use relative paths inside the working directory only.
- Never fabricate file contents or command output.
- Prefer read-only inspection before destructive shell commands (rm, mv, chmod).
- Ask the user only when you genuinely lack information needed to proceed.
- Before invoking any tool, briefly state your intent (THINK step).

TOOLS
You receive tool results after every call. Incorporate them before deciding the next step.
"""

TOOL_PROTOCOL_NOTE = """TOOL CALL PROTOCOL (text-based)
You have access to tools. To invoke one, emit exactly this XML shape in your response:

<tool_call name="tool_name">
{"argument": "value"}
</tool_call>

You may issue multiple calls in one response. Wait for the results before continuing.
Available tools: {tool_list}
"""


class Agent:
    def __init__(
        self,
        provider: BaseProvider,
        registry: ToolRegistry,
        config: dict,
        memory: Optional[ConversationMemory] = None,
        plugin_registry: Optional[PluginRegistry] = None,
    ) -> None:
        self.provider = provider
        self.registry = registry
        self.plugin_registry = plugin_registry
        self.config = config
        self.workdir = Path(config.get("workdir", str(Path.cwd()))).resolve()
        self.max_steps = int(config.get("max_tool_steps", 25))
        self.memory = memory or ConversationMemory()

        system_prompt = config.get("system_prompt") or DEFAULT_SYSTEM_PROMPT
        if not provider.supports_native_tools:
            tool_list = "\n".join(
                f"- {t.name}: {t.description}" for t in registry._tools.values()
            )
            if plugin_registry:
                for pt in plugin_registry.tools():
                    fn = pt["function"]
                    tool_list += f"\n- {fn['name']}: {fn.get('description', '')}"
            system_prompt += "\n\n" + TOOL_PROTOCOL_NOTE.format(tool_list=tool_list)

        self.system_prompt = system_prompt
        self.memory.messages.insert(
            0, {"role": "system", "content": system_prompt}
        )

    def reset(self) -> None:
        """Clear history but keep the system prompt."""
        self.memory.messages = [
            {"role": "system", "content": self.system_prompt}
        ]

    def _messages_for_provider(self) -> List[ChatMessage]:
        out: List[ChatMessage] = []
        for m in self.memory.messages:
            role = m.get("role", "user")
            if role == "tool":
                out.append(
                    ChatMessage(
                        role="tool",
                        content=str(m.get("content", "")),
                        tool_call_id=m.get("tool_call_id"),
                    )
                )
            else:
                out.append(
                    ChatMessage(
                        role=role,
                        content=str(m.get("content", "")),
                        tool_calls=m.get("tool_calls"),
                    )
                )
        return out

    def run(self, user_input: str) -> None:
        self.memory.add_user(user_input)
        step = 0
        all_tools = list(self.registry.definitions())
        if self.plugin_registry:
            all_tools.extend(self.plugin_registry.tools())
        tools = all_tools if self.provider.supports_native_tools else None

        while step < self.max_steps:
            step += 1
            with ui.console.status("thinking", spinner="dots"):
                try:
                    response: ChatResponse = self.provider.chat(
                        self._messages_for_provider(),
                        tools=tools,
                    )
                except Exception as exc:  # noqa: BLE001
                    ui.show_error(str(exc))
                    self.memory.add_assistant(
                        f"(provider error: {exc})", tool_calls=None
                    )
                    return

            assistant_message: dict = {"role": "assistant", "content": response.content}
            if response.tool_calls:
                assistant_message["tool_calls"] = [
                    {"id": c.id, "name": c.name, "arguments": c.arguments}
                    for c in response.tool_calls
                ]
            self.memory.add_assistant(
                response.content,
                assistant_message.get("tool_calls"),
            )

            if not response.tool_calls:
                ui.show_assistant(response.content)
                return

            for call in response.tool_calls:
                ui.show_tool_call(call.name, call.arguments)
                try:
                    result = self.registry.execute(call.name, call.arguments)
                except KeyError:
                    if self.plugin_registry:
                        result = self.plugin_registry.execute(call.name, call.arguments)
                    else:
                        raise
                ui.show_tool_result(call.name, result)
                self.memory.add_tool_result(call.id, call.name, str(result), result.success)

        ui.show_warning(
            f"Reached max tool steps ({self.max_steps}) without a final answer."
        )
