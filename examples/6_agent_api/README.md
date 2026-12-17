# 6 Agent API

## What if

The agent was the API? One `POST /ask` endpoint answers anything with the agent and records the tool calls behind
each answer. When the same kind of question has come in four times, a Hardener agent writes a Python function
from three of them. The function is reviewed, including on the fourth question it never saw, and only if it
passes does it get its own route, which answers with no model call.

## Run it

```
uv run workshop run 6
```

The script drives the service in-process and prints, in order: four spending questions answered by the model,
the Hardener's code and every review check, the new route called directly, and `/ask` sending a matching question
to the route and a different question to the model, with timings for each.

To serve it on port 8769 and send your own questions:

```
uv run python examples/6_agent_api/main.py --serve
# POST http://127.0.0.1:8769/ask  {"question": "How much did I spend on dining in November?"}
# GET  http://127.0.0.1:8769/log
```

## How it's built

| What | Where |
|---|---|
| The API agent: 4.1's agent, told to filter by category | `service.py:34` |
| A kind of question: the same set of tools | `service.py:55` |
| Fourth of a kind: ask the Hardener, add the route if it passes | `service.py:61` |
| A generated route: missing parameters and errors come back as JSON | `service.py:74` |
| `/ask`: reviewed route first, then the model, then log the calls | `service.py:88` |
| The Hardener agent and what it must return | `hardening.py:75`, `hardening.py:84` |
| Static review: top-level code, imports, banned names and attributes, bank writes | `hardening.py:129`, `hardening.py:158` |
| Running reviewed code with limited builtins and a read-only bank | `hardening.py:223` |
| Full review, ending with reproducing the agent's numbers | `hardening.py:234` |
| Hold one question back, retry with the reasons, up to three attempts | `hardening.py:303` |

The held-out question is the current month. Date code written only from past months often picks the wrong year
for it, and the review catches that before the route goes live. The review compares the code with the agent's
answers, so if the agent itself was wrong on those questions the review cannot tell.

The static review is a teaching deny-list. It blocks the escapes it names (dunder attributes, `str.format`,
`match` patterns, modules reached through other modules, attribute assignment, code that runs at load time),
and the code then runs in this process with a short list of builtins. That can be bypassed by someone who
works at it. A real deployment runs generated code in an isolated sandbox with no network or credentials, and
has a person review it before it serves traffic.
