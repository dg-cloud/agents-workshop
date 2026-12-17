# 5.3 A2A

## What if

The bank's agent could ask another bank's agent? Before opening a dispute, the Disputes agent asks the merchant's bank,
a separate service with its own agent card, whether a refund is already on its way.

## Run it

```
uv run workshop run 5.3
```

The script starts `merchant_bank.py` on port 8768, waits for its agent card, prints it, then asks about the
Streamly charge on December 9. The merchant bank replies that a refund was issued on December 12, so the agent
tells the customer not to dispute and no dispute is opened. The server is stopped at the end.

To run the merchant bank on its own and read its card:

```
uv run python examples/5_team/3_a2a/merchant_bank.py
# then open http://127.0.0.1:8768/.well-known/agent-card.json
```

## How it's built

| What | Where |
|---|---|
| The merchant bank's records and its lookup tool | `merchant_bank.py:28`, `merchant_bank.py:36` |
| The merchant bank's own agent | `merchant_bank.py:42` |
| Each A2A message becomes one agent run | `merchant_bank.py:55` |
| The agent card: name, endpoint, protocol version, skills | `merchant_bank.py:68` |
| `ask_merchant_bank`: one A2A message, reply as text | `main.py:37` |
| Disputes agent from 5.1 plus the A2A tool and a refund-first rule | `main.py:53` |
| Start the server, wait for the card, run, stop | `main.py:80` |

Neither side sees the other's prompt, tools or data. The only contract is the agent card and plain-language
messages, which is what lets two companies' agents work together.
