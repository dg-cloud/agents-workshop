# 5.1 Handoffs

## What if

A team handled it? A front desk agent reads the customer's message and hands the conversation to a Disputes
agent or a Fraud agent. Each specialist has a short prompt and only the tools its job needs.

## Run it

```bash
uv run workshop run 5.1
uv run workshop explain 5.1
```

Not interactive, no port; it exits on its own. Two questions run in turn. The duplicate Lisbon hotel charge
goes to Disputes, which checks the deadline in the current card terms and opens a dispute for the extra copy
only. Two unrecognised Gearloft Outdoor charges go to Fraud, which freezes the card. Bank state
(`.state/bank.json`) is reset first, so the run gives the same dispute reference every time.

## What you'll see

gpt-4.1 on 2026-12-16 (11 seconds). Each line names the agent that acted:

```text
     goal  I think the Lisbon hotel charged me twice in November. Can you sort it out?
   step 1  [Front desk] get_transactions({"since":"2026-11-01","until":"2026-11-30","category":"travel"})
  handoff  Front desk -> Disputes
   step 2  [Disputes] search_policies({"query":"card dispute deadline"})
   step 3  [Disputes] open_dispute({"transaction_id":"T-5013","reason":"Duplicate charge for Lisbon hotel (Casa Alfama Hotel) on 2026-11-03."})
  observe  [Disputes] dispute D-7001 opened for T-5013

     goal  There are two charges from Gearloft Outdoor in November that I don't recognise. [...]
  handoff  Front desk -> Fraud
   step 1  [Fraud] get_transactions({"since":"2026-11-01","until":"2026-11-30","category":""})
   step 2  [Fraud] get_accounts({})
   step 3  [Fraud] freeze_card({"card_id":"CARD-1001-PRM","reason":"Suspected fraud: Unauthorised Gearloft Outdoor charges in November."})
  observe  [Fraud] card CARD-1001-PRM frozen
```

The front desk sometimes looks up the transactions before handing off, as in the first question. gpt-4.1-mini
routed both questions the same way and got the same dispute reference and frozen card.

## How it's built

| What | Where |
|---|---|
| Shared facts every specialist starts with | `main.py:25` |
| Disputes agent: policies, transactions, open_dispute | `main.py:31` |
| Fraud agent: transactions, accounts, freeze_card | `main.py:48` |
| Front desk: 4.1's agent, renamed, with two handoffs | `main.py:66` |
| Reset state, then run both questions | `main.py:75` |

The SDK turns each handoff into a tool named `transfer_to_<agent>`, so choosing a specialist is the same
decision as choosing a tool. Each specialist's `handoff_description` is what the front desk reads to decide.

## Try this

| Change | What should happen |
|---|---|
| Add a question "What is my checking balance?" to `QUESTIONS` at `main.py:17` | The front desk answers it itself; no `handoff` line |
| Delete `handoff_description` at `main.py:50` | Routing to Fraud gets less reliable, because the front desk has only the agent's name to go on |
| Remove "For a duplicate charge, dispute only the extra copy" from `main.py:38` | Disputes may open a dispute for both copies, as 4.3's first task did |

## Read next

| Link | Why read it |
|---|---|
| [OpenAI Agents SDK: handoffs](https://openai.github.io/openai-agents-python/handoffs/) | `handoff()`, input filters and the recommended prompt prefix |
| [OpenAI Agents SDK: agent orchestration](https://openai.github.io/openai-agents-python/multi_agent/) | Handoffs compared with agents as tools |
| [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) (Anthropic, 2024) | Routing, the pattern the front desk implements |
| [A practical guide to building AI agents](https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents/) (OpenAI) | When to split one agent into several, and the manager and decentralized patterns |
