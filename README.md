# Agent workshop: thinking in agents, beyond the chat window

Runnable Python examples for a 90-minute workshop for developers who have used AI assistants but have not
built an agent. Everything runs on one fictional bank and the OpenAI Agents SDK (0.27), against OpenAI or
Azure OpenAI. Each stop asks a "what if" question, shows it working, then opens the folder to name the
building blocks. Each example starts from an earlier example's agent and adds one thing.

## Set up

You need Python 3.13 (uv installs it if missing), [uv](https://docs.astral.sh/uv/getting-started/installation/)
and an API key for OpenAI or an Azure OpenAI deployment.

```bash
git clone https://github.com/dg-cloud/agents-workshop.git   # private: needs access
cd agents-workshop
uv sync
export OPENAI_API_KEY=sk-...       # or the Azure variables below
uv run workshop list               # every example, in deck order; needs no key
uv run workshop run 1.2            # run one example
uv run workshop explain 2          # what example 2's agent adds to the one it builds on
```

Run every command from the repo root. `workshop run` starts the example in its own folder, so files it writes
(memory, skills) land next to its code.

| Setting | What it does | Default |
|---|---|---|
| `OPENAI_API_KEY` | OpenAI key. Used when `AZURE_OPENAI_ENDPOINT` is not set | none |
| `WORKSHOP_MODEL` | OpenAI model name | `gpt-4.1` |
| `AZURE_OPENAI_ENDPOINT` | Switches every example to Azure OpenAI when set | none |
| `AZURE_OPENAI_API_KEY` | Azure key | none |
| `AZURE_OPENAI_DEPLOYMENT` | Azure deployment name, used in place of `WORKSHOP_MODEL` | none |
| `AZURE_OPENAI_API_VERSION` | Azure API version | `2025-04-01-preview` |
| `WORKSHOP_BANK` | The bank's name in every prompt and page | `Harbor Bank` |
| `WORKSHOP_SERVE` | Serve the pages of 2 and 5.2 on all interfaces, with or without a terminal | unset (127.0.0.1, terminal only) |

The examples call the model through Chat Completions, which every Azure OpenAI deployment supports. Azure is
untested: every recorded run used OpenAI. Tracing upload to platform.openai.com is turned off
(`src/agent_workshop/model.py:15`), because Azure-only keys cannot reach it. Every customer, account and
policy in `fixtures/bank/` is made up, and "today" is fixed at 2026-12-16 so the answers stay the same.

## The stops

| Id | What if | Interactive | Port | Read |
|---|---|---|---|---|
| 1.1 to 1.5 | A customer could ask about their money? A model call, one tool call, the loop, memory and knowledge from scratch, then the SDK | 1.3 is a terminal chat | none | [examples/1_ask](examples/1_ask/README.md) |
| 2 | It wrote the document with you? A report built and edited beside the chat | A browser page | 8765 | [examples/2_documents](examples/2_documents/README.md) |
| 3 | The bank's tools appeared in your assistant, with their own screens? MCP plus an MCP App | The local host is a browser page | 8766, 8767 | [examples/3_mcp_apps](examples/3_mcp_apps/README.md) |
| 4.1 to 4.3 | It knew today's policy and remembered you? Retrieval, memory, skills | No | none | [examples/4_knows_you](examples/4_knows_you/README.md) |
| 5.1 to 5.3 | A team of agents handled it? Handoffs, parallel writers with a checker, A2A | 5.2 is a browser page | 8765, 8768 | [examples/5_team](examples/5_team/README.md) |
| 6 | The agent was the API? Frequent questions become reviewed code | `--serve` mode | 8769 | [examples/6_agent_api](examples/6_agent_api/README.md) |
| h1, h2 | Homework: an event-started fraud alert with human approval; guardrails | h1 asks y/N | none | [homework](homework/README.md) |

Each stop's README has the same sections: what if, run it, what you'll see (real output), how it's built
(with `file:line` references), try this, and read next. The session plan is
[docs/workshop-plan.html](docs/workshop-plan.html).

Examples 1.3, 2, 5.2 and h1 behave differently without a terminal (piped output, CI, a recording). 1.3 answers
one fixed question, 2 and 5.2 run one fixed request and print the steps and the final Markdown, and h1
approves the freeze itself and says so.

## Which model

Every example was run on 2026-12-16 with `gpt-4.1` and `gpt-4.1-mini` on OpenAI, and every run exited 0. There
is no `gpt-4.1` log for 1.5 or 4.2; those READMEs show the `gpt-4.1-mini` output. The full table, including the
runs where a model got a number wrong, is in [docs/results.md](docs/results.md).

`gpt-4.1` is the default and the model the "what you'll see" excerpts come from. `gpt-4.1-mini` runs every
example, but slips more: in the recorded runs it told a customer there was no hotel charge (1.4), skipped
looking up the charges it was asked about (4.1), and ignored the prompt change that h2 uses to trip its
output check. Wording differs on every run with either model.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `Cannot serve on port 8765` | 2 or 5.2 is still running (they share the port) | Stop the other one with Ctrl+C, then run again |
| `address already in use` on 8766, 8767 or 8769 | The MCP server (`--http`), the MCP Apps host, or 6's `--serve` is still running | Stop it with Ctrl+C. To find it: `lsof -i :8767` |
| `merchant bank exited with code ... before it started listening` (5.3) | Port 8768 is taken, often by a merchant bank started by hand | Stop that process, then run 5.3 again |
| `merchant bank did not start within 20s` (5.3) | The merchant bank process is slow to import | Run it alone (`uv run python examples/5_team/3_a2a/merchant_bank.py`) to see its error, then retry |
| Example 3 hangs or times out at start | The MCP server is a child process; its first import is slow on some laptops | The client waits 30 seconds (`examples/3_mcp_apps/agent.py:27`). Run `uv run python examples/3_mcp_apps/server.py` alone to see any import error |
| The MCP Apps host page shows no card | The card loads the MCP Apps library from cdn.jsdelivr.net | Use a connection with internet access. Pages 2 and 5.2 work offline; they serve their Markdown renderer locally |
| Page 2 or 5.2 shows old events | The page was left open from an earlier run | It reloads itself when the server restarts. Reload by hand if it does not |
| `The api_key client option must be set`, or `KeyError: 'AZURE_OPENAI_API_KEY'` | Key missing, or Azure half set up | Set `OPENAI_API_KEY`, or all three Azure variables |
| `AuthenticationError` (401) | The key is wrong or revoked | Check the key with your provider |
| `No example '7'. Known: ...` | The id does not exist | `uv run workshop list` prints the ids |
| A dispute is "already open" or a card is already frozen | Bank state from an earlier run | Examples that change state reset it at start. To reset by hand, delete `.state/bank.json` |

## Read next

| Link | Why read it |
|---|---|
| [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) (Anthropic, 2024) | Workflows against agents, and the small set of patterns most production systems use |
| [A practical guide to building AI agents](https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents/) (OpenAI) | When an agent is worth building, and how to design its model, tools, instructions and safeguards |
| [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) (Anthropic, 2025) | How to choose what text an agent sees on each turn, which is what memory, retrieval and skills all do |
| [OpenAI Agents SDK: agents](https://openai.github.io/openai-agents-python/agents/) | The `Agent` class every example clones |
| [ReAct](https://arxiv.org/abs/2210.03629) (Yao et al., 2022) | The paper behind "think, call a tool, read the result, repeat" |
| [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) (Anthropic, 2026) | How to test an agent whose output changes from run to run |

## Add an example

Make a numbered folder with a `main.py` whose docstring's first line is the what-if question, and keep the run
behind `if __name__ == "__main__":`. Start from an earlier agent with
`agent_workshop.chapters.load("1.5").agent.clone(...)`; `workshop explain` then shows what yours adds. If
you clone some other agent from the loaded example (a specialist rather than its `agent`), set
`BASE = <that agent>` in your `main.py` so `explain` compares against it.
