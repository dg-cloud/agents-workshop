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

None of the three is interactive, none opens a port, and each exits on its own.

| Example | State it writes | Reset |
|---|---|---|
| 4.1 | None | none needed |
| 4.2 | `2_remembers_goals/memory.sqlite` | Deleted at the start of every run |
| 4.3 | `3_learns_procedures/skills/<name>/SKILL.md`, disputes in `.state/bank.json` | Skills folder, 4.2's database and bank state are all cleared at the start of every run |

To keep a skill between runs, comment out the `shutil.rmtree` line at `3_learns_procedures/main.py:74`.

## What you'll see

Excerpts from runs on 2026-12-16. All runs are in [docs/results.md](../../docs/results.md).

**4.1, gpt-4.1 (4 seconds).** The agent finds the charges and the current terms, and gives a date:

```text
   step 1  get_transactions({"since": "2026-11-01", "until": "2026-11-30", "category": "travel"})
   step 2  search_policies({"query": "dispute deadline for card charges"})
...
   answer  You were charged twice by Casa Alfama Hotel, Lisbon, on November 3, 2026, for $451.20 each. Based on the most recent Harbor Bank Card Terms (effective 2026-10-01), you can dispute card transactions—including duplicate charges—within 120 days of the transaction date.

Since the charges occurred on November 3, 2026, you have until March 3, 2027, to file a dispute.
```

gpt-4.1-mini searched the policies only, cited v4, and gave no date or transaction.

**4.2, gpt-4.1-mini** (no gpt-4.1 log was recorded). The goal goes into SQLite and comes back in a new run's
instructions:

```text
--- conversation 1 ---
   step 1  remember({"key":"savings_goal_house_deposit","value":"$40,000 by December 2027"})
   sqlite  - savings_goal_house_deposit: $40,000 by December 2027

--- conversation 2: a new run, nothing carried over except the database ---
     goal  How did my spending look in November?
[...]
You also transferred $600 into your Goal Saver for your house deposit savings.

Let me know if you'd like insights on how this spending impacts your progress toward your $40,000 house deposit goal by December 2027.
```

Conversation 2 never mentions the goal, yet the answer does. The same answer put travel at $1,074.47, which is
wrong (travel plus fees is $1,024.47); nothing in 4.2 checks the arithmetic.

**4.3, gpt-4.1 (11 seconds).** Task 1 disputes both copies. The customer's correction becomes a skill, and
task 2, in a new conversation, reads it first:

```text
   step 2  open_dispute({"transaction_id": "T-5012", "reason": "Duplicate charge for Lisbon hotel, also appears as T-5013"})
   step 3  open_dispute({"transaction_id": "T-5013", "reason": "Duplicate charge for Lisbon hotel, also appears as T-5012"})
...
   step 2  save_skill({"name":"card-dispute-procedure","description":"Use this for any request to dispute a card transaction.", ...
...
--- task 2: a different dispute, a brand-new conversation ---
   step 2  read_skill({"name":"card-dispute-procedure"})
   step 3  search_policies({"query":"card dispute deadline"})
   step 4  open_dispute({"transaction_id":"T-5028","reason":"Was charged for Streamly on December 9, 2026, after cancelling the subscription on November 20, 2026."})
```

gpt-4.1-mini disputed only the extra copy in task 1, saved a skill named `dispute-check-procedure`, and called
`read_skill` as its first step in task 2.

## How it's built

| Step | Building block | Where |
|---|---|---|
| 4.1 | Retrieval: `search_policies` plus rules for which document wins and how to cite | `1_todays_policy/main.py:21`, `src/agent_workshop/bank.py` (`search_policies`) |
| 4.2 | Memory: a SQLite table and a `remember` tool | `2_remembers_goals/main.py:20`, `:26` |
| 4.2 | Instructions written as a function that reads memory at the start of each run | `2_remembers_goals/main.py:45`, `:54` |
| 4.3 | Skills: corrected steps saved as `skills/<name>/SKILL.md` | `3_learns_procedures/main.py:23` |
| 4.3 | Only names and descriptions sit in the prompt; `read_skill` loads the steps | `3_learns_procedures/main.py:34`, `:40`, `:56` |
| 4.3 | Clean start, then task, correction, new task | `3_learns_procedures/main.py:73` |

Each step clones the previous step's agent, so `workshop explain` shows exactly what was added. The policy
files are in `fixtures/bank/policies/`: card terms v3 (superseded, 60 days), v4 (current, 120 days) and a
forum post claiming 30 days.

## Try this

| Change | What should happen |
|---|---|
| In 4.1, change `QUESTION` at `1_todays_policy/main.py:18` to "What is the foreign transaction fee in 2026?" | The agent cites the 2026 fee schedule over the 2025 one |
| In 4.2, add a third conversation asking "What am I saving for?" | It answers from the database without calling a tool |
| Run 4.3, then open `3_learns_procedures/skills/*/SKILL.md` | The file has `name` and `description` front matter and the steps, in the Agent Skills layout |

## Read next

| Link | Why read it |
|---|---|
| [Retrieval-augmented generation](https://arxiv.org/abs/2005.11401) (Lewis et al., 2020) | The original retrieval-plus-generation paper behind 4.1 |
| [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) (Anthropic, 2025) | Memory, retrieval and skills as three ways to choose what the model sees |
| [OpenAI Agents SDK: sessions](https://openai.github.io/openai-agents-python/sessions/) | The SDK's built-in conversation memory, including a SQLite backend, compared with 4.2's hand-built table |
| [OpenAI Agents SDK: context management](https://openai.github.io/openai-agents-python/context/) | Local context for your code and the text the model sees; 4.2's instruction function is the second kind |
| [Agent Skills specification](https://agentskills.io/specification) | The `SKILL.md` format 4.3 writes, and why only names and descriptions load at start |
