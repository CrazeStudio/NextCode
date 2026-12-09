"""Command-line interface for NextCode."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

from . import ui
from .agent import Agent
from .config import DEFAULT_CONFIG, load_config, save_config, provider_defaults
from .memory import ConversationMemory
from .plugins import GitHubMCPPlugin, PluginRegistry
from .providers import (
    GeminiProvider,
    NVIDIAProvider,
    OpenAIProvider,
    OpenRouterProvider,
)
from .tools import (
    EditTool,
    GlobTool,
    GrepTool,
    ListDirTool,
    ReadTool,
    ShellTool,
    TodoTool,
    WriteTool,
)
from .tools.registry import ToolRegistry

PROVIDER_CLASSES = {
    "nvidia": NVIDIAProvider,
    "openrouter": OpenRouterProvider,
    "openai": OpenAIProvider,
    "gemini": GeminiProvider,
}

HELP_TEXT = """
[bold]NextCode commands:[/bold]
  /help            Show this help message
  /exit, /quit     Exit NextCode
  /clear           Clear the conversation history
  /provider        Show or switch provider (nvidia, openrouter, gemini, openai)
  /model           Show or set the model
  /tools           List available tools
  /config          Show current configuration
  /key             Set the API key interactively
  /workdir         Show or set the working directory
  /history         Show the current conversation summary
  /plugins         List installed plugins and their status
  /plugin          Enable/disable a plugin (usage: /plugin enable <name> [token])

[bold]Environment:[/bold]
  NEXTCODE_API_KEY  API key for the selected provider
  NEXTCODE_CONFIG   Path to config file (default ~/.nextcode/config.json)

[bold]Usage examples:[/bold]
  nextcode                              # interactive mode
  nextcode --prompt "explain this repo" # single-shot mode
  nextcode --provider openai --model gpt-4o
  nextcode --gui                        # launch web chat UI
"""


def build_provider(name: str, cfg: dict) -> object:
    cls = PROVIDER_CLASSES[name]
    defaults = provider_defaults(name)
    api_key = cfg.get("api_key") or ""
    return cls(
        api_key=api_key,
        base_url=cfg.get("base_url") or defaults.get("base_url", ""),
        model=cfg.get("model") or defaults.get("model", ""),
        temperature=float(cfg.get("temperature", 0.2)),
        max_tokens=int(cfg.get("max_tokens", 4096)),
    )


def build_registry(workdir: str) -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(ReadTool(workdir, int(DEFAULT_CONFIG["max_file_read_bytes"])))
    registry.register(WriteTool(workdir))
    registry.register(EditTool(workdir))
    registry.register(ShellTool(workdir, int(cfg_shell_timeout(DEFAULT_CONFIG))))
    registry.register(GrepTool(workdir))
    registry.register(GlobTool(workdir))
    registry.register(ListDirTool(workdir))
    registry.register(TodoTool())
    return registry


def cfg_shell_timeout(cfg: dict) -> int:
    return int(cfg.get("shell_timeout", DEFAULT_CONFIG["shell_timeout"]))


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="nextcode",
        description="NextCode — a lightweight AI coding agent engine.",
    )
    parser.add_argument(
        "--provider",
        choices=sorted(PROVIDER_CLASSES),
        help="LLM provider (default: nvidia)",
    )
    parser.add_argument("--model", help="Model name (provider default if omitted)")
    parser.add_argument("--api-key", help="API key (env NEXTCODE_API_KEY also works)")
    parser.add_argument(
        "--workdir", default=".", help="Working directory (default: current directory)"
    )
    parser.add_argument(
        "--prompt", "-p", help="Run a single prompt and exit (non-interactive)"
    )
    parser.add_argument(
        "--no-color", action="store_true", help="Disable colored output"
    )
    parser.add_argument(
        "--version", action="version", version="nextcode 0.1.0"
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="Launch the graphical web chat UI (FastAPI + uvicorn)",
    )
    parser.add_argument(
        "--host", default="127.0.0.1", help="GUI server host (default: 127.0.0.1)"
    )
    parser.add_argument(
        "--port", type=int, default=8000, help="GUI server port (default: 8000)"
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)

    if args.no_color:
        from rich.console import Console

        ui.console = Console(force_terminal=False, color_system=None)

    cfg = load_config()
    if args.provider:
        cfg["provider"] = args.provider
    if args.model:
        cfg["model"] = args.model
    if args.api_key:
        cfg["api_key"] = args.api_key
    cfg["workdir"] = str(Path(args.workdir).resolve())
    save_config(cfg)

    if args.gui:
        import uvicorn

        from .server import app

        ui.show_info(f"Launching NextCode GUI at http://{args.host}:{args.port}")
        uvicorn.run(app, host=args.host, port=args.port, log_level="info")
        return 0

    provider = build_provider(cfg["provider"], cfg)
    registry = build_registry(cfg["workdir"])

    plugin_registry = PluginRegistry()
    plugin_registry.register(GitHubMCPPlugin())
    plugin_cfg = cfg.get("plugins", {}).get("github_mcp", {})
    if plugin_cfg.get("enabled") and plugin_cfg.get("token"):
        plugin_registry.enable("github_mcp", plugin_cfg)

    memory = ConversationMemory()
    agent = Agent(provider, registry, cfg, memory, plugin_registry)

    ui.show_banner(provider.name, provider.model, str(agent.workdir))

    if args.prompt:
        agent.run(args.prompt)
        return 0

    while True:
        try:
            user_input = ui.prompt_user()
        except (EOFError, KeyboardInterrupt):
            ui.console.print("\n[bold]Goodbye![/bold]")
            return 0

        if not user_input or not user_input.strip():
            continue
        line = user_input.strip()

        if line.startswith("/"):
            handled = _handle_command(line, agent, cfg, registry, plugin_registry)
            if handled == "exit":
                ui.console.print("[bold]Goodbye![/bold]")
                return 0
            if handled == "continue":
                continue
            agent.run(line[1:].strip() if line[1:].strip() else user_input)
            continue

        agent.run(line)

    return 0


def _handle_command(
    line: str,
    agent: Agent,
    cfg: dict,
    registry: ToolRegistry,
    plugin_registry: PluginRegistry,
) -> str:
    parts = line[1:].strip().split(None, 1)
    cmd = parts[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""

    if cmd in ("help", "h"):
        ui.console.print(HELP_TEXT)
        return "continue"
    if cmd in ("exit", "quit", "q"):
        return "exit"
    if cmd == "clear":
        agent.reset()
        ui.show_info("Conversation cleared.")
        return "continue"
    if cmd == "provider":
        if arg:
            if arg not in PROVIDER_CLASSES:
                ui.show_error(
                    f"Unknown provider '{arg}'. Choices: {', '.join(PROVIDER_CLASSES)}"
                )
            else:
                cfg["provider"] = arg
                defaults = provider_defaults(arg)
                cfg["model"] = defaults.get("model", "")
                cfg["base_url"] = defaults.get("base_url", "")
                save_config(cfg)
                agent.provider = build_provider(arg, cfg)
                ui.show_info(f"Provider switched to {arg} (model {cfg['model']})")
        else:
            ui.show_info(f"Current provider: {cfg['provider']}")
        return "continue"
    if cmd == "model":
        if arg:
            cfg["model"] = arg
            save_config(cfg)
            agent.provider.model = arg
            ui.show_info(f"Model set to {arg}")
        else:
            ui.show_info(f"Current model: {cfg['model']}")
        return "continue"
    if cmd == "tools":
        rows = [
            [t.name, t.description.split(".")[0], "builtin"]
            for t in registry._tools.values()
        ]
        if plugin_registry:
            for pt in plugin_registry.tools():
                fn = pt["function"]
                rows.append([fn["name"], fn.get("description", ""), "plugin"])
        ui.show_table("Available tools", ["Tool", "Description", "Source"], rows)
        return "continue"
    if cmd == "config":
        ui.show_table(
            "Configuration",
            ["Key", "Value"],
            [[k, str(v)] for k, v in sorted(cfg.items())],
        )
        return "continue"
    if cmd == "key":
        from rich.prompt import Prompt

        key = Prompt.ask("API key", password=True)
        cfg["api_key"] = key
        save_config(cfg)
        agent.provider.api_key = key
        ui.show_info("API key saved.")
        return "continue"
    if cmd == "workdir":
        if arg:
            new_dir = Path(arg).expanduser().resolve()
            if not new_dir.is_dir():
                ui.show_error(f"Not a directory: {new_dir}")
            else:
                cfg["workdir"] = str(new_dir)
                save_config(cfg)
                agent.workdir = new_dir
                ui.show_info(f"Working directory set to {new_dir}")
        else:
            ui.show_info(f"Current workdir: {agent.workdir}")
        return "continue"
    if cmd == "history":
        msgs = agent.memory.messages
        ui.show_info(f"{len(msgs)} message(s) in current session")
        for m in msgs[-5:]:
            role = m.get("role", "?")
            content = str(m.get("content", ""))[:100]
            ui.console.print(f"[dim]{role}:[/dim] {content}")
        return "continue"
    if cmd == "plugins":
        rows = [
            [p["name"], p["description"], "enabled" if p["enabled"] else "disabled"]
            for p in plugin_registry.list_plugins()
        ]
        ui.show_table("Plugins", ["Name", "Description", "Status"], rows)
        return "continue"

    if cmd == "plugin":
        sub = arg.split(None, 1)
        subcmd = sub[0].lower() if sub else ""
        subarg = sub[1].strip() if len(sub) > 1 else ""
        if subcmd == "enable":
            pname = subarg.split(None, 1)[0] if subarg else ""
            token = ""
            if len(subarg.split(None, 1)) > 1:
                token = subarg.split(None, 1)[1]
            if pname not in plugin_registry._plugins:
                ui.show_error(
                    f"Unknown plugin '{pname}'. Available: "
                    + ", ".join(plugin_registry._plugins.keys())
                )
            else:
                plugin_registry.enable(pname, {"token": token})
                cfg.setdefault("plugins", {})[pname] = {"enabled": True, "token": token}
                save_config(cfg)
                ui.show_info(f"Plugin '{pname}' enabled.")
        elif subcmd == "disable":
            pname = subarg
            if pname not in plugin_registry._plugins:
                ui.show_error(f"Unknown plugin '{pname}'.")
            else:
                plugin_registry.disable(pname)
                cfg.setdefault("plugins", {})[pname] = {
                    "enabled": False,
                    "token": cfg.get("plugins", {}).get(pname, {}).get("token", ""),
                }
                save_config(cfg)
                ui.show_info(f"Plugin '{pname}' disabled.")
        else:
            ui.show_error(
                "Usage: /plugin enable <name> [token] | /plugin disable <name>"
            )
        return "continue"

    ui.show_error(f"Unknown command: /{cmd}. Type /help for commands.")
    return "continue"
