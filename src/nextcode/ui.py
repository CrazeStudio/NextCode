"""Rich-based UI helpers for NextCode."""
from __future__ import annotations

import json
from typing import Any, Dict

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt
from rich.syntax import Syntax
from rich.table import Table

console = Console()


def show_banner(provider: str, model: str, workdir: str) -> None:
    console.print(
        Panel(
            f"[bold]NextCode[/bold] v0.1.0 — AI coding agent\n"
            f"Provider: [cyan]{provider}[/cyan]  Model: [cyan]{model}[/cyan]\n"
            f"Workdir: [cyan]{workdir}[/cyan]\n"
            "Type your request, or a command starting with [bold]/[/bold] "
            "(e.g. [bold]/help[/bold]). Press [bold]Ctrl-D[/bold] to exit.",
            title="nextcode",
            border_style="magenta",
        )
    )


def show_assistant(content: str) -> None:
    console.print(Panel(Markdown(content), title="assistant", border_style="green"))


def show_tool_call(name: str, arguments: Dict[str, Any]) -> None:
    body = json.dumps(arguments, indent=2, ensure_ascii=False)
    try:
        syntax = Syntax(body, "json", theme="monokai", line_numbers=False)
    except Exception:
        syntax = body
    console.print(
        Panel(syntax, title=f"tool call: {name}", border_style="yellow")
    )


def show_tool_result(name: str, result: Any) -> None:
    output = str(result)
    if not result.success if hasattr(result, "success") else False:
        border = "red"
    else:
        border = "blue"
    console.print(
        Panel(output, title=f"tool result: {name}", border_style=border)
    )


def show_error(message: str) -> None:
    console.print(f"[bold red]Error:[/bold red] {message}")


def show_warning(message: str) -> None:
    console.print(f"[bold yellow]Warning:[/bold yellow] {message}")


def show_info(message: str) -> None:
    console.print(f"[bold blue]Info:[/bold blue] {message}")


def prompt_user() -> str:
    return Prompt.ask("\n[bold blue]nextcode[/bold blue] >")


def show_table(title: str, columns: list[str], rows: list[list[str]]) -> None:
    table = Table(title=title)
    for col in columns:
        table.add_column(col)
    for row in rows:
        table.add_row(*row)
    console.print(table)
