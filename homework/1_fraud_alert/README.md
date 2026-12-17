# h1 Fraud alert

## What if

An event started the agent, and a person approved the risky step? A card network reports an unusual charge.
The agent runs with no user message, compares the charge with three months of history, and asks to freeze the
card. The freeze waits for a person.

## Run it

```bash
uv run workshop run h1
uv run workshop explain h1
```

| Mode | What happens |
|---|---|
| In a terminal | The run pauses and asks `approve? [y/N]`. Answer `y` to freeze the card. Answer `n` (or press Enter) and the agent writes a "please confirm this charge" alert instead, and no card is frozen |
| Without a terminal (piped, CI) | It approves automatically and prints a note saying so |

No port; it exits once the alert is written. The bank's frozen cards are reset at the start, and the last line
reads them from `.state/bank.json`, so it shows what happened rather than what the model said.

## What you'll see

gpt-4.1 on 2026-12-16 without a terminal (5 seconds). The pause comes first in the output because the trace of
the whole run is printed after it resumes:

```text
    event  {"type": "card.authorization", "card": "CARD-1001-PRM", "merchant": "Voltis Electronics Online, Riga LV", "amount": 1849.0, "currency": "USD", "time": "2026-12-16T03:12:44", "channel": "card not present"}
   paused  1 call(s) waiting for a person; nothing has run yet
 approval  freeze_card({"card_id":"CARD-1001-PRM","reason":"Large electronics purchase at Voltis Electronics Online is inconsistent with prior transaction history."})
 approval  no terminal attached, so approving automatically for this demo
  resumed  the run continued from the saved state
     goal  (no user message) Voltis Electronics Online, Riga LV $1849.00
   step 1  get_transactions({"since":"2026-09-16","until":"2026-12-16","category":""})
...
   step 2  freeze_card({"card_id":"CARD-1001-PRM","reason":"Large electronics purchase at Voltis Electronics Online is inconsistent with prior transaction history."})
  observe  card CARD-1001-PRM frozen
   answer  The card ending in 1001 has been charged $1,849.00 at Voltis Electronics Online (Riga, Latvia) via an online transaction.
[...]
     bank  frozen cards: [{'card': 'CARD-1001-PRM', 'reason': 'Large electronics purchase at Voltis Electronics Online is inconsistent with prior transaction history.', 'on': '2026-12-16'}]
```

gpt-4.1-mini paused for the same call and, once approved, froze the same card. The `n` path was not part of
the recorded runs.

## How it's built

| What | Where |
|---|---|
| The card event that starts the run | `main.py:21` |
| `freeze_card` wrapped with `needs_approval=True` | `main.py:33` |
| 5.1's Fraud agent with new instructions and the guarded tool | `main.py:35` |
| Ask a person, or auto-approve without a terminal | `main.py:50` |
| Pause, save state, approve or reject, resume | `main.py:67` |

When the model calls a tool marked `needs_approval`, the run returns with `result.interruptions` set and the
tool not yet called. `result.to_state()` saves the run, `state.approve(item)` or `state.reject(item)` records
the decision, and `Runner.run_sync(agent, state)` carries on from there.

## Try this

| Change | What should happen |
|---|---|
| Run it in a terminal and answer `n` | The answer asks the customer to confirm the charge, and the last line reads `no cards frozen` |
| Change the event at `main.py:24` and `main.py:25` to "Fresh Fields Market" and 64.20 | The charge fits the history, so the agent should not ask to freeze: no `paused` line, and `no cards frozen` |
| Pass a function as `needs_approval` at `main.py:33` instead of `True` | The SDK calls it with the tool's arguments, so the pause can depend on them; see the human-in-the-loop page below |
| Save the state with `state.to_json()` and resume it in a later process | The same approval works across processes, as an approval queue would need |

## Read next

| Link | Why read it |
|---|---|
| [OpenAI Agents SDK: human in the loop](https://openai.github.io/openai-agents-python/human_in_the_loop/) | `needs_approval`, interruptions, and saving and resuming run state |
| [OWASP Top 10 for LLM applications](https://genai.owasp.org/llm-top-10/) | Excessive agency (LLM06): why a tool that changes something gets a person in the loop |
| [A practical guide to building AI agents](https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents/) (OpenAI) | When to plan for human intervention: high-risk actions and repeated failures |
