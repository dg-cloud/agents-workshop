# Agent workshop

Python examples, one folder each, run in order with [uv](https://docs.astral.sh/uv/).

```
examples/
  01_hello/          first example
  02_shared/         imports the shared package
  03_local_file/     reads a file next to main.py
  _template/         copy this to add an example (skipped by the runner)
src/agent_workshop/  shared code
```

Folders under `examples/` that contain `main.py` are examples. Names starting with `_` or `.` are ignored. `workshop run --all` runs the rest in folder-name order and stops at the first failure.

## Setup

```bash
uv sync
```

The agent examples (10 onward) use the OpenAI Agents SDK. Set one of:

| Provider | Variables |
|---|---|
| Azure OpenAI | `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT`, optional `AZURE_OPENAI_API_VERSION` (default `2025-04-01-preview`) |
| OpenAI | `OPENAI_API_KEY`, optional `WORKSHOP_MODEL` (default `gpt-4.1`) |

Azure is used whenever `AZURE_OPENAI_ENDPOINT` is set. The examples have been run on OpenAI only; Azure is untested.

## Research agent line

| Run | What it adds |
|---|---|
| `uv run workshop run 10` | One file, no framework: prompt, tool, loop, and a chat you can type into |
| `uv run workshop run 11` | Model only: cannot see private, this-week data |
| `uv run workshop run 12` | Two Python functions as tools |
| `uv run workshop run 13` | The same tools served over MCP and discovered |
| `uv run workshop run 14` | Retrieval over `fixtures/corpus` with citations and a conflict |
| `uv run workshop run 15` | SQLite memory, loaded into the prompt, that survives a new conversation |

The plan for the session is `docs/workshop-plan.html`.

## Run

```bash
uv run workshop list
uv run workshop run 01
uv run workshop run 02_shared
uv run workshop run --all
```

A single file also runs on its own:

```bash
uv run python examples/01_hello/main.py
```

## Add an example

```bash
cp -r examples/_template examples/04_my_example
```

Put the code in `main.py`. Shared helpers go in `src/agent_workshop/` and are imported as `agent_workshop`.
