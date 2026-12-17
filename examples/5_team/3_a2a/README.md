# 5.3 A2A

## What if

The bank's agent could ask another bank's agent? Before opening a dispute, the Disputes agent asks the
merchant's bank, a separate service with its own agent card, whether a refund is already on its way. The two
talk over A2A (Agent2Agent), an open protocol for agents run by different organisations.

## Run it

```bash
uv run workshop run 5.3
uv run workshop explain 5.3
```

Not interactive; it exits on its own. The script starts `merchant_bank.py` on port 8768, waits up to 20
seconds for its agent card, prints the card, then asks about the Streamly charge on December 9. The merchant
bank process is stopped at the end, and the bank's disputes are reset at the start.

To run the merchant bank on its own and read its card (no model call until something sends it a message):

```bash
uv run python examples/5_team/3_a2a/merchant_bank.py
```

Then open <http://127.0.0.1:8768/.well-known/agent-card.json>. Stop it with Ctrl+C before running 5.3 again,
because both use port 8768.

## What you'll see

gpt-4.1 on 2026-12-16 (9 seconds). The card first, then the conversation:

```text
     card  {
  "name": "Meridian Merchant Services",
  "description": "Answers card-issuing banks: has this merchant already refunded this charge?",
  "supportedInterfaces": [
    {
      "url": "http://127.0.0.1:8768/a2a",
      "protocolBinding": "JSONRPC",
...
  handoff  Front desk -> Disputes
   step 1  [Disputes] search_policies({"query": "card dispute deadline"})
   step 2  [Disputes] get_transactions({"since": "2026-12-09", "until": "2026-12-09", "category": "subscriptions"})
   step 3  [Disputes] ask_merchant_bank({"question":"Has Streamly already issued a refund for a $15.99 charge made on December 9, 2026, to a customer who cancelled their subscription on November 20, 2026?"})
  observe  [Disputes] Yes, Streamly has already issued a refund for the $15.99 charge. The refund was issued on December 12, 2026, with reference RF-88213, and it will reach the cardholder in 3 to 5 business days.
   answer  [Disputes] Streamly has already issued a refund for the $15.99 charge from December 9, 2026. [...]
 disputes  no open disputes
```

The last line is read from the bank's state after the run: no dispute was opened. gpt-4.1-mini reached the same
answer and also opened no dispute.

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
messages, which lets two companies' agents work together without sharing code.

## Try this

| Change | What should happen |
|---|---|
| Change the question at `main.py:29` to one about the Gearloft Outdoor $412.00 charge on November 28 | The merchant bank finds no refund for that amount, so the Disputes agent opens a dispute. Word it as a billing problem; a charge the customer does not recognise goes to Fraud |
| Delete the Streamly row from `REFUNDS` at `merchant_bank.py:28` | The merchant bank answers "no refund", and the run ends with an open dispute instead of `no open disputes` |
| While `merchant_bank.py` runs alone, `curl http://127.0.0.1:8768/.well-known/agent-card.json` | The same JSON 5.3 prints, which is all another bank needs to find and call this agent |

## Read next

| Link | Why read it |
|---|---|
| [A2A protocol specification](https://a2a-protocol.org/latest/specification/) | Messages, tasks and the agent card (section 8) |
| [A2A agent discovery](https://a2a-protocol.org/latest/topics/agent-discovery/) | Why the card lives at `/.well-known/agent-card.json` and other ways to find agents |
| [OpenAI Agents SDK: tools](https://openai.github.io/openai-agents-python/tools/) | `ask_merchant_bank` is an ordinary function tool; the remote agent is invisible to the model |
| [OWASP Top 10 for LLM applications](https://genai.owasp.org/llm-top-10/) | Prompt injection (LLM01): a reply from another company's agent is untrusted input to yours |
