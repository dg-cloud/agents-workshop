# 5.2 Parallel writers

## What if

What if several writers drafted at once, and a checker added up the numbers? An Editor plans the report,
one Writer agent per section drafts at the same time, and a check written in Python compares every dollar
amount in the document with November's real totals. The Editor fixes whatever the check finds.

## Run it

```
uv run workshop run 5.2
```

In a terminal this serves stop 2's page at <http://localhost:8765>. Ask "Write my November spending report
with your writers, then check the numbers". The chat names each writer on its tool calls, and the check's
result opens from its chip.

Without a terminal it runs that request once and prints the steps and the final Markdown.

## How it's built

| Building block | Where |
|---|---|
| Stop 2's agent, document and server, loaded once so everyone shares one document | `main.py:32` |
| A Writer agent per section, with a write tool that can touch only its own section | `main.py:44`, `main.py:53` |
| An async tool that starts the writers and waits for all of them with `asyncio.gather` | `main.py:69`, `main.py:80` |
| The studio's hooks passed to every writer run, so the page shows who did what | `main.py:80` |
| November totals computed in code, in `Decimal` | `main.py:115` |
| The check: every dollar amount in the document against those totals | `main.py:128` |
| The Editor: Studio cloned with `draft_sections` and `check_numbers` | `main.py:191` |

A writer that fails is named in `draft_sections`' result and the others carry on. The check reports a number
as a mismatch only when it is close to a total its line names (one category, the categories it names added
together, or overall spending); other figures, such as an average, are listed as unverified and the Editor
leaves them alone.
