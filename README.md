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

`WORKSHOP_BANK` sets the fictional bank's name (default `Harbor Bank`). All customers, accounts and policies in `fixtures/bank/` are made up.

## The chapters

Each chapter asks a "what if" and starts from the previous chapter's agent, adding one thing (`agent_workshop.chapters.previous`).

| Run | What if… | Adds |
|---|---|---|
| `uv run workshop run 10` | …a customer could just ask about their money? | One file, no framework: prompt, tool, loop, and a chat you can type into |
| `uv run workshop run 11` | (same) | The same agent in the Agents SDK |
| `uv run workshop run 12` | …the agent wrote the document while you watched? | Document tools and a browser page at `localhost:8765` |
| `uv run workshop run 20` | …we wrote a tool once and every assistant could use it? | The bank's tools served over MCP |
| `uv run workshop run 30` | …it answered from today's policy, not last year's? | Policy search with citations and a conflict |
| `uv run workshop run 40` | …it remembered your goals? | SQLite memory loaded into the prompt |
| `uv run workshop run 41` | …it learned the bank's procedures as it worked? | A customer's correction saved as a skill and followed next time |

Examples 10 and 12 are interactive in a terminal: 10 opens a chat, 12 serves the page. Under `run --all` they answer one fixed question instead. To serve 12 from a remote machine, set `WORKSHOP_SERVE=1`.

The plan for the session is `docs/workshop-plan.html`; its chapter list predates the bank and is being rewritten.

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
