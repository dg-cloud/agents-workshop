# Stop 4: knows today's policy and remembers you

## What if

The assistant answered from the current rules, remembered your goals between conversations, and learned
the bank's procedures when someone corrected it?

## Run it

```bash
uv run workshop run 4.1   # policy search with citations; old terms and a forum post disagree
uv run workshop run 4.2   # a savings goal saved in one conversation, used in the next
uv run workshop run 4.3   # a correction saved as a skill, followed in a new conversation
uv run workshop explain 4.3
```

## How it's built

| Step | Building block | Where |
|---|---|---|
| 4.1 | Retrieval: `search_policies` plus rules for which document wins and how to cite | `1_todays_policy/main.py`, `src/agent_workshop/bank.py` (`search_policies`) |
| 4.2 | Memory: a SQLite table, a `remember` tool, and instructions written as a function that reads it each run | `2_remembers_goals/main.py` |
| 4.3 | Skills: corrected steps saved as `skills/<name>/SKILL.md`; only names and descriptions sit in the prompt, `read_skill` loads the steps | `3_learns_procedures/main.py` |

Each step clones the previous step's agent, so `workshop explain` shows exactly what was added.
Memory and skills are files next to the example; every run deletes them first so the demo starts clean.
