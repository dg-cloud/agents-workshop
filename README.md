# Agent workshop: thinking in agents, beyond the chat window

Runnable examples for a 90-minute workshop for developers who have used AI assistants but have not built an
agent. Everything runs on one fictional bank and the OpenAI Agents SDK, against Azure OpenAI or OpenAI. Each
stop asks a "what if" question, shows it working, then opens the folder to name the building blocks. Each
example starts from an earlier example's agent and adds one thing.

## Run it

```bash
uv sync
export OPENAI_API_KEY=...        # or the Azure variables below
uv run workshop list
uv run workshop run 1.2
uv run workshop explain 2        # what example 2's agent adds to the one it builds on
```

| Provider | Variables |
|---|---|
| Azure OpenAI | `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT`, optional `AZURE_OPENAI_API_VERSION` (default `2025-04-01-preview`) |
| OpenAI | `OPENAI_API_KEY`, optional `WORKSHOP_MODEL` (default `gpt-4.1`) |

Azure is used whenever `AZURE_OPENAI_ENDPOINT` is set. The examples have been run on OpenAI only; Azure is
untested. `WORKSHOP_BANK` sets the bank's name (default `Harbor Bank`); every customer, account and policy in
`fixtures/bank/` is made up.

## The stops

| Id | What if… | Folder |
|---|---|---|
| 1.1–1.5 | …a customer could ask about their money? Model call, one tool call, the loop, memory and knowledge from scratch, then the SDK | `examples/1_ask` |
| 2 | …it wrote the document with you? A browser studio at `localhost:8765` | `examples/2_documents` |
| 3 | …the bank's tools appeared in your assistant, with their own screens? MCP plus an MCP App | `examples/3_mcp_apps` |
| 4.1–4.3 | …it knew today's policy and remembered you? Retrieval, memory, skills | `examples/4_knows_you` |
| 5.1–5.3 | …a team of agents handled it? Handoffs, parallel writers with a checker, A2A | `examples/5_team` |
| 6 | …the agent was the API? Frequent questions become reviewed code | `examples/6_agent_api` |
| h1, h2 | Homework: an event-started fraud alert with human approval; guardrails | `homework/` |

Each folder has a README with what if, run it, and how it's built. The session plan is
[`docs/workshop-plan.html`](docs/workshop-plan.html).

Examples 1.3, 2 and 5.2 are interactive in a terminal (a chat, or a page). Run without a terminal they answer
one fixed question instead. To serve a page from a remote machine, set `WORKSHOP_SERVE=1`.

## Add an example

Make a numbered folder with a `main.py` whose docstring's first line is the what-if question, and keep the run
behind `if __name__ == "__main__":`. Start from an earlier agent with
`agent_workshop.chapters.load("1.5").agent.clone(...)`; `workshop explain` then shows what yours adds. If
you clone some other agent from the loaded example (a specialist rather than its `agent`), set
`BASE = <that agent>` in your `main.py` so `explain` compares against it.
