# NextCode

A professional, lightweight, ultra-flexible AI coding agent engine — in the style of **Claude Code** and **OpenCode** — for **Linux and Termux**.

NextCode gives an AI model a rich set of coding tools (read, write, edit, shell, grep, glob, directory listing, todo planning) and lets it autonomously inspect, modify, test, and improve your codebase through a natural-language terminal interface.

## Supported providers

| Provider | Default base URL | Notes |
|---|---|---|
| **NVIDIA** (default) | `https://integrate.api.nvidia.com/v1` | NVIDIA NIM — get a key at build.nvidia.com |
| **OpenRouter** | `https://openrouter.ai/api/v1` | Access to hundreds of models via one key |
| **OpenAI** | `https://api.openai.com/v1` | GPT models |
| **Gemini** | `https://generativelanguage.googleapis.com/v1beta` | Google Gemini models |

Set `NEXTCODE_API_KEY` or store the key in `~/.nextcode/config.json`.

## Installation

### One-liner installer (Linux & Termux)

```bash
git clone https://github.com/CrazeStudio/NextCode.git
cd NextCode
chmod +x install.sh
./install.sh
```

### Manual install

```bash
pip install -e .
python3 nextcode --help
```

## Usage

```bash
nextcode
nextcode --prompt "explain how this repo is structured"
nextcode --provider openrouter --model anthropic/claude-3.5-sonnet
nextcode --provider openai --model gpt-4o
nextcode --provider gemini --model gemini-1.5-pro
nextcode --api-key sk-... --prompt "write a unit test for src/foo.py"
nextcode --workdir ~/my-project
```

### Interactive commands

| Command | What it does |
|---|---|
| `/help` | Show commands |
| `/provider` | Show/switch provider |
| `/model` | Show/set the model |
| `/tools` | List available tools |
| `/config` | Show configuration |
| `/key` | Set API key interactively |
| `/workdir` | Show/set working directory |
| `/clear` | Clear conversation |
| `/history` | Show recent messages |
| `/exit` or `/quit` | Exit |
| `Ctrl-D` | Exit |

## Built-in tools

* **read** — read a file with line numbers
* **write** — create or overwrite a file
* **edit** — replace a string in a file
* **shell** — run shell commands (with timeout)
* **grep** — regex search across files
* **glob** — find files matching a pattern
* **list_dir** — list directory contents
* **todo** — add/list/complete/clear todo items

## Configuration

Config lives in `~/.nextcode/config.json`.

Environment variable: `NEXTCODE_API_KEY`.

## Architecture

`nextcode` — CLI entry point
`src/nextcode/` — cli, agent, config, memory, ui, providers/, tools/

File operations are confined to the working directory.

## License

MIT — Inspired by Claude Code and OpenCode. Built by CrazeStudio.
https://github.com/CrazeStudio/NextCode