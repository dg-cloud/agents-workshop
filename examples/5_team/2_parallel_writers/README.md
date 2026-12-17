# 5.2 Parallel writers

## What if

Several writers drafted at once, and a checker added up the numbers? An Editor plans the report, one Writer
agent per section drafts at the same time, and a check written in Python compares every dollar amount in the
document with November's real totals. The Editor fixes whatever the check finds.

## Run it

```bash
uv run workshop run 5.2
uv run workshop explain 5.2
```

| Mode | What happens | Stop it |
|---|---|---|
| In a terminal | Serves stop 2's page at <http://localhost:8765>. Ask "Write my November spending report with your writers, then check the numbers". The chat names each writer on its tool calls, and the check's result opens from its chip | Ctrl+C |
| Without a terminal | Runs that request once, prints the steps and the final Markdown, and exits | Exits on its own |
| `WORKSHOP_SERVE=1` | Serves on all interfaces, as in stop 2 | Ctrl+C |

Port 8765 is shared with stop 2; stop one before starting the other. The document lives in memory and is
gone when the server stops. Each writer gets up to 10 turns; one that fails is named in the result and the
others carry on.

## What you'll see

gpt-4.1 on 2026-12-16 without a terminal (10 seconds; this is the second of three recorded runs). The writers'
steps interleave because they run at the same time. The check finds a total that is $2 too high and the
Editor fixes it:

```text
    step  Editor · draft_sections Summary, Account Balances, Spending by Category, Top Transactions, Notes
          wrote 5 sections
    step  Writer: Top Transactions · get_transactions 2026-11-01
    step  Writer: Account Balances · get_transactions bills
    step  Writer: Notes · get_transactions 2026-11-01
    step  Writer: Summary · get_transactions 2026-11-01
    step  Writer: Spending by Category · get_transactions groceries
...
    step  Editor · check_numbers
          Totals computed in code from 16 November transactions (spending leaves out income and the transfer to savings):
...
            total spending: $2,493.73
          Dollar amounts found in the document: 18.
          Mismatches:
          - Summary: says $2,495.73 in 'In November 2026, total spending on your Harbor Bank accounts and cards was $2,495.73. [...]'; total spending is $2,493.73
          - Account Balances: says $2,495.73 in '| Checking/Spending     | (prev. bal)      | $2,495.73      | $4,850.00     | (prev. bal) + $4,850.00 - $2,495.73 |'; total spending is $2,493.73
    step  Editor · replace_text Summary
          changed text in 'Summary'
    step  Editor · replace_text Account Balances
          changed text in 'Account Balances'
```

The Editor fixed the first $2,495.73 in the Account Balances row, missed the second one in the same row, and
did not run the check again, so the final report still shows it once. The third run found no mismatches. The first run flagged a correct
figure and the Editor made it wrong; that run probably used older code (see
[docs/results.md](../../../docs/results.md)).

gpt-4.1-mini, on `main`, caught dining written as $215.99 and fixed it, but listed a sentence that put total
spending at $3,022.53 as unverified and left it wrong. A fix for that case is in PR #4, not yet merged. In
the one run on PR #4's code, the mini Editor wrote every section itself and never started the writers.

## How it's built

| Building block | Where |
|---|---|
| Stop 2's agent, document and server, loaded once so everyone shares one document | `main.py:32` |
| A Writer agent per section, with a write tool that can touch only its own section | `main.py:44`, `main.py:53` |
| An async tool that starts the writers and waits for all of them with `asyncio.gather` | `main.py:69`, `main.py:80` |
| The studio's hooks passed to every writer run, so the page shows who did what | `main.py:81` |
| November totals computed in code, in `Decimal` | `main.py:115` |
| The check: every dollar amount in the document against those totals | `main.py:128` |
| The Editor: Studio cloned with `draft_sections` and `check_numbers` | `main.py:191` |

The check reports a number as a mismatch only when it is close to a total its line names (one category, the
categories it names added together, or overall spending). Other figures, such as an average, are listed as
unverified and the Editor leaves them alone. These line numbers will move when PR #4 merges.

## Try this

| Change | What should happen |
|---|---|
| In the page, after the report is done, ask "Change the dining total to $250, then check the numbers" | The check lists the $250 line as a mismatch against $216.00 and the Editor puts it back |
| Set `max_turns=10` to `max_turns=1` at `main.py:82` | Writers fail with `MaxTurnsExceeded`; `draft_sections` names them and lists the sections still empty |
| Ask for the report without "then check the numbers" | The Editor may skip `check_numbers`, and nothing catches a wrong total |

## Read next

| Link | Why read it |
|---|---|
| [OpenAI Agents SDK: agent orchestration](https://openai.github.io/openai-agents-python/multi_agent/) | Orchestrating in code with `asyncio.gather`, as `draft_sections` does |
| [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) (Anthropic, 2024) | Parallelization and evaluator-optimizer, the two patterns this example joins |
| [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) (Anthropic, 2026) | Code-based graders against model-based ones; `check_numbers` is a code-based grader run inside the agent |
| [OpenAI Agents SDK: running agents](https://openai.github.io/openai-agents-python/running_agents/) | `max_turns`, hooks and `RunConfig`, all passed to each writer run |
