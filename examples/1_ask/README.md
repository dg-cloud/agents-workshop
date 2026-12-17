# Stop 1: ask about your money

## What if

A customer could ask the bank's assistant about their own money and get a true answer?

## Run it

```bash
uv run workshop run 1.1   # one model call: it cannot see the account
uv run workshop run 1.2   # one tool call: it asks, the program fetches, it answers
uv run workshop run 1.3   # the loop, from scratch, as a chat in the terminal
uv run workshop run 1.4   # knowledge and memory, from scratch
uv run workshop run 1.5   # the same agent in the OpenAI Agents SDK
uv run workshop explain 1.5
```

## How it's built

| Step | Building block | Where |
|---|---|---|
| 1.1 | A model call: messages in, one message out | `1_ask_the_model/main.py:17` |
| 1.2 | A tool: a JSON Schema the model reads, a function the program runs | `2_one_tool_call/main.py:19`, `:38` |
| 1.3 | The agent loop: call the model, run what it asks for, repeat until it answers in words | `3_agent_loop/main.py:48` |
| 1.4 | Knowledge: a search tool whose results land in the conversation | `4_memory_and_knowledge/main.py:48` |
| 1.4 | Short-term memory: the messages list, resent on every call | `4_memory_and_knowledge/main.py:91` |
| 1.4 | Long-term memory: a file written by a tool and read into the system prompt | `4_memory_and_knowledge/main.py:27`, `:33` |
| 1.5 | `Agent`, `function_tool` and `Runner` doing 1.3's work | `5_agent_sdk/main.py:18` |

The model never reaches the bank's systems. It writes a request for a tool, and the program decides
whether to run it. Everything later in the workshop adds tools, context or other agents around this same loop.
