# Stop 2: documents

## What if

What if the agent wrote the document with you? It builds a November spending report on a page beside the
chat, then changes it when you ask: move a section, shorten the summary, or explain a sentence you select.

## Run it

```bash
uv run workshop run 2
uv run workshop explain 2
```

| Mode | What happens | Stop it |
|---|---|---|
| In a terminal | Prints `Open http://localhost:8765 and ask: Build my November spending report` and serves the page. Type in the page's chat, or select text and click "Ask about this" | Ctrl+C in the terminal |
| Without a terminal (piped, CI) | Builds the report, asks for one edit, prints every step and the final Markdown, then exits | Exits on its own |
| `WORKSHOP_SERVE=1` | Serves the page on all interfaces (0.0.0.0), with or without a terminal, for a remote machine behind a port forward. The page has no sign-in | Ctrl+C |

Port 8765 is shared with 5.2, so only one of them can run at a time. The document lives in memory: stopping
the server clears it, and nothing is written to disk. The page needs no internet connection; its Markdown
renderer (`web/marked.min.js`, marked 12.0.2) is served by the studio server.

## What you'll see

Excerpt from a gpt-4.1 run on 2026-12-16 without a terminal (17 seconds). In the page, the same steps appear
as chips in the chat and the document grows section by section.

```text
     you  Build my November spending report
    step  Studio · set_title November 2026 Spending Report
          title is now 'November 2026 Spending Report'
    step  Studio · get_transactions 2026-11-01
    step  Studio · get_accounts
    step  Studio · write_section Summary
          added 'Summary' at the end
    step  Studio · write_section Breakdown by Category
          added 'Breakdown by Category' after 'Summary'
...
     you  Move the section about unusual charges to the top and cut the summary to two sentences
    step  Studio · read_document
    step  Studio · write_section Unusual Charges and Alerts
          added 'Unusual Charges and Alerts' at the end
    step  Studio · move_section Unusual Charges and Alerts
          moved 'Unusual Charges and Alerts' to the top
    step  Studio · replace_text Summary
          changed text in 'Summary'
```

The edit reads the document first, then changes only what was asked. The figures in that run's report were
not all right: it stated $2,498.43 spent and dining at $215.00, where the bank's records give $2,493.73 and
$216.00. Nothing in stop 2 checks the arithmetic; 5.2 adds a check written in code.

gpt-4.1-mini built a report with three sections and made the edit by removing the summary, writing a new one,
and moving the unusual-charges section to the top.

## How it's built

| Building block | Where |
|---|---|
| The document, with a version number per section so the page flashes only what changed | `document.py:19`, `document.py:37` |
| One tool per editing verb: read, write a section, replace text, rename, remove, move | `document.py:61` to `document.py:137` |
| 1.5's agent cloned as Studio with those tools and how to edit with a reader | `agent.py:15` |
| Page or one-shot run, chosen by whether there is a terminal | `main.py:28` |
| A RunHooks subclass that records every tool call as an event | `backend/server.py:71` |
| Tool calls run one at a time, so sections land in the order the model asked for | `backend/server.py:41` |
| The conversation carries over between questions (`to_input_list()`) | `backend/server.py:114`, `backend/server.py:124` |
| Selected text sent with the message | `backend/server.py:106` |
| Listens on 127.0.0.1 unless `WORKSHOP_SERVE` is set; a clear message when the port is taken | `backend/server.py:204`, `backend/server.py:208` |
| The page: a document that redraws only changed sections, and a chat with one chip per tool call | `web/index.html:213`, `web/index.html:261` |
| "Ask about this" on selected text | `web/index.html:353` |
| Polling `/state` every 400ms, reloading when the server restarts | `web/index.html:392` |

## Try this

| Change | What should happen |
|---|---|
| In the page, select a figure in the report, click "Ask about this" and ask "Where does this number come from?" | The agent reads the section named in the message and answers about that figure |
| Ask "Rename Summary to Overview" | One `rename_section` chip, and only that heading flashes |
| Delete `move_section` from `TOOLS` at `document.py:137`, restart, and ask for a section to move | The agent has no move verb, so it rewrites or removes and re-adds sections instead |
| Run `WORKSHOP_BANK="Northwind Credit Union" uv run workshop run 2` | The page header and the report name the new bank |

## Read next

| Link | Why read it |
|---|---|
| [OpenAI Agents SDK: results](https://openai.github.io/openai-agents-python/results/) | `to_input_list()`, which carries the conversation into the next turn |
| [OpenAI Agents SDK: running agents](https://openai.github.io/openai-agents-python/running_agents/) | `RunConfig`, turn limits and how a run continues a conversation |
| [Writing effective tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents) (Anthropic, 2025) | Why small, well-named tools with short receipts, as in `document.py`, steer a model better than one large tool |
| [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) (Anthropic, 2024) | The evaluator-optimizer pattern that the edit loop here and the check in 5.2 grow into |
