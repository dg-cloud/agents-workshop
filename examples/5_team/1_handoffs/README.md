# 5.1 Handoffs

## What if

A team handled it? A front desk agent reads the customer's message and hands the conversation to a Disputes
agent or a Fraud agent. Each specialist has a short prompt and only the tools its job needs.

## Run it

```
uv run workshop run 5.1
uv run workshop explain 5.1
```

Two questions run in turn. The duplicate Lisbon hotel charge goes to Disputes, which checks the deadline in the
current card terms and opens a dispute for the extra copy only. Two unrecognised Gearloft Outdoor charges go to
Fraud, which freezes the card. Bank state is reset first, so the run gives the same dispute reference every time.

## How it's built

| What | Where |
|---|---|
| Disputes agent: policies, transactions, open_dispute | `main.py:31` |
| Fraud agent: transactions, accounts, freeze_card | `main.py:48` |
| Front desk: 4.1's agent, renamed, with two handoffs | `main.py:66` |
| Reset state, then run both questions | `main.py:75` |

The SDK turns each handoff into a tool named `transfer_to_<agent>`, so choosing a specialist is the same decision
as choosing a tool. Each specialist's `handoff_description` is what the front desk reads to decide.
