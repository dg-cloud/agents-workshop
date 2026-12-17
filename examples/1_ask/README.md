# Stop 1: ask about your money

## What if

A customer could ask the bank's assistant about their own money and get a true answer?

Six small steps build one agent. 1.1 to 1.5 use the plain OpenAI client and no agent framework, so every
part is visible. 1.6 rebuilds the same loop in the OpenAI Agents SDK, and every later stop starts from it.
Memory (1.4) and knowledge (1.5) are separate: one is a file in the prompt, the other is a search over documents.

## Run it

```bash
uv run workshop run 1.1   # one model call: it cannot see the account
uv run workshop run 1.2   # one tool call: it asks, the program fetches, it answers
uv run workshop run 1.3   # the loop, from scratch, as a chat in the terminal
uv run workshop run 1.4   # memory: a file read into the next conversation's prompt
uv run workshop run 1.5   # knowledge: chunk, rank, cite, then check the citation
uv run workshop run 1.6   # the same loop in the OpenAI Agents SDK
uv run workshop explain 1.6
```

| Example | Interactive | Stop it | State it writes |
|---|---|---|---|
| 1.1, 1.2 | No. Each asks one fixed question and exits | Exits on its own | None |
| 1.3 | Yes, in a terminal: type questions, press Enter on an empty line to quit. Without a terminal it answers "What did I spend on travel last month?" and exits | Empty line, or Ctrl+C | None; the conversation lives in memory only |
| 1.4 | No. Two scripted conversations | Exits on its own | `4_memory/memory.json`, deleted at the start of every run |
| 1.5 | No. One fixed question, then a citation check | Exits on its own | None |
| 1.6 | No. One fixed question | Exits on its own | None |

No ports are used. Each run makes 1 to 6 model calls.

## What you'll see

Excerpts from recorded runs on 2026-12-16. Wording changes from run to run; the steps and totals are what to
check. All runs are listed in [docs/results.md](../../docs/results.md).

**1.1, gpt-4.1.** The model has no access to the account, so it says so (other runs may invent a number):

```text
YOU:   What did I spend on travel last month?
MODEL: I don’t have access to your private account information or transaction history. To find out how much you spent on travel last month, please log into your Harbor Bank online banking or mobile app and filter your transactions by category (“Travel”) and date (November 2026). If you need step-by-step instructions, let me know!
```

gpt-4.1-mini gave the same kind of refusal.

**1.2, gpt-4.1.** The model writes a request, the program runs it, and the result goes back:

```text
MODEL ASKS:  get_transactions({'since': '2026-11-01', 'until': '2026-11-30', 'category': 'travel'})
TOOL RETURNS:
T-5012  2026-11-03  Casa Alfama Hotel, Lisbon      -451.20 USD  travel  (EUR 412.80)
T-5013  2026-11-03  Casa Alfama Hotel, Lisbon      -451.20 USD  travel  (EUR 412.80)
T-5018  2026-11-07  SkyBridge Airlines              -95.00 USD  travel  (seat upgrade)

ANSWER:      Last month, you spent a total of $997.40 on travel. This includes:
```

gpt-4.1-mini made the same call and gave the same total.

**1.3, gpt-4.1, without a terminal.** One question needs one step here; in the chat, try one that needs two:

```text
STEP 1: model calls get_transactions({'since': '2026-11-01', 'until': '2026-11-30', 'category': 'travel'})
        tool returns:
T-5012  2026-11-03  Casa Alfama Hotel, Lisbon      -451.20 USD  travel  (EUR 412.80)
...
ANSWER: Last month, you spent a total of $997.40 USD on travel. Here are the details:
```

**1.4, gpt-4.1, 2026-12-17.** Conversation 1 saves the goal and recalls it from the messages list. Conversation 2 starts a new list and still knows the goal, because the prompt was rebuilt from `memory.json`.

```text
YOU:    I'm saving for a house deposit: $40,000 by December 2027. Please keep that in mind.
STEP 1: model calls remember({'fact': 'The customer is saving for a house deposit of $40,000 by December 2027.'})
        tool returns:
saved
...
YOU:    What did I just tell you my target was?
AGENT:  You told me your target is to save $40,000 for a house deposit by December 2027.
...
--- conversation 2: a new messages list; only memory.json carried over ---
YOU:    What did I transfer to savings in November, and how does that leave my house deposit goal?
STEP 1: model calls get_transactions({'since': '2026-11-01', 'until': '2026-11-30', 'category': 'transfer'})
        tool returns:
T-5011  2026-11-02  Transfer to Goal Saver         -600.00 USD  transfer
AGENT:  In November 2026, you transferred $600 to your savings (Goal Saver).
```

**1.5, gpt-4.1, 2026-12-17.** The library lists every document and whether it is still in force. The search keeps Card Terms v4 and shows the two passages it refused. The check accepts the answer because it cites that passage and the "120 days" in it.

```text
library: 7 passages
  [current] Card disputes (Card Terms v4)  2026-10-01
  [superseded] Card disputes (Card Terms v3)  2024-05-01
  [unverified] Forum post: you only get 30 days to dispute  2026-11-30
...
STEP 2: model calls search_knowledge({'query': 'transaction dispute deadline'})
        tool returns:
Follow these passages. Cite each claim as [title, date].
[current] Card disputes (Card Terms v4) | Harbor Bank Card Terms v4, current | 2026-10-01
...within 120 days of the transaction date.
These also matched, and they disagree. Do not follow them:
[superseded] Card disputes (Card Terms v3) ... within 60 days ...
[unverified] Forum post: you only get 30 days to dispute ...
AGENT:  Yes, you can still dispute the extra Lisbon hotel charge. According to the current Harbor Bank Card Terms v4 (effective 2026-10-01), you have 120 days from the date of the transaction to file a dispute.
CHECK:  check passed: Card disputes (Card Terms v4) (2026-10-01) was retrieved, and "120 days" is in that passage
```

**1.6, gpt-4.1-mini** (the 2026-12-16 log; gpt-4.1 on 2026-12-17 made the same two lookups, October $684.00 and November $997.40). The SDK runs the loop:

```text
     goal  Compare my travel spending in November with October.
   step 1  get_transactions({"since": "2026-10-01", "until": "2026-10-31", "category": "travel"})
   step 2  get_transactions({"since": "2026-11-01", "until": "2026-11-30", "category": "travel"})
   answer  In October, your travel spending was $684.00 for a flight to Lisbon.
[...]
So, your travel spending increased from $684.00 in October to $997.40 in November.
```

## How it's built

| Step | Building block | Where |
|---|---|---|
| 1.1 | A model call: messages in, one message out | `1_ask_the_model/main.py:17` |
| 1.2 | A tool: a JSON Schema the model reads, a function the program runs | `2_one_tool_call/main.py:19`, `:38` |
| 1.3 | The agent loop: call the model, run what it asks for, repeat until it answers in words | `3_agent_loop/main.py:48` |
| 1.3 | The chat, or one question when there is no terminal | `3_agent_loop/main.py:70`, `:80` |
| 1.4 | Short-term memory: the messages list, resent on every call | `4_memory/main.py:89` |
| 1.4 | Long-term memory: a file written by a tool and read into the system prompt | `4_memory/main.py:19`, `:25` |
| 1.5 | Chunk each policy, and mark it current, superseded, or unverified | `5_knowledge/main.py:52` |
| 1.5 | Rank: keep the current passage, and show the ones that disagree | `5_knowledge/main.py:88` |
| 1.5 | Check the answer cites a retrieved passage, and that its day-count is in it | `5_knowledge/main.py:116` |
| 1.6 | `Agent`, `function_tool` and `Runner` doing 1.3's work | `6_agent_sdk/main.py:18` |

The model never reaches the bank's systems. It writes a request for a tool, and the program decides
whether to run it. Everything later in the workshop adds tools, context or other agents around this same loop.

## Try this

| Change | What should happen |
|---|---|
| In the 1.3 chat, ask "Compare my travel spending in November with October" | Two `get_transactions` calls, one per month, before the answer |
| In 1.3, set `max_steps` to 1 at `3_agent_loop/main.py:49` and ask the same question | After the first round of lookups the loop prints `Stopped: hit the step limit.` and no answer |
| Run 1.4 twice | The same output both times: `memory.json` is deleted at the start |
| In 1.5, delete the conflict lines at `5_knowledge/main.py:104` | The tool returns only Card Terms v4, so the room never sees the 60-day and 30-day claims |

## Read next

| Link | Why read it |
|---|---|
| [Function calling](https://developers.openai.com/api/docs/guides/function-calling) (OpenAI) | The request-and-result round trip 1.2 does by hand, in the API's own terms |
| [ReAct](https://arxiv.org/abs/2210.03629) (Yao et al., 2022) | The loop in 1.3: reason, act with a tool, observe, repeat |
| [Toolformer](https://arxiv.org/abs/2302.04761) (Schick et al., 2023) | Early evidence that models can learn when and how to call tools |
| [Retrieval-augmented generation](https://arxiv.org/abs/2005.11401) (Lewis et al., 2020) | The paper that named the R in RAG, which 1.5 does in miniature: chunk, retrieve, cite |
| [OpenAI Agents SDK: running agents](https://openai.github.io/openai-agents-python/running_agents/) | What `Runner.run` does on each turn, and the turn limit |
| [OpenAI Agents SDK: tools](https://openai.github.io/openai-agents-python/tools/) | How `function_tool` writes the schema from a function's type hints and docstring |
