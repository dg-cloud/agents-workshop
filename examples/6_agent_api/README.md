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
| A kind of question: the same tools with the same argument names | `service.py:53` |
| Fourth of a kind: ask the Hardener, add the route if it passes | `service.py:58` |
| `/ask`: reviewed route first, then the model, then log the calls | `service.py:78` |
| The Hardener agent and what it must return | `hardening.py:46`, `hardening.py:55` |
| Static review: imports, banned names, dunder access, bank writes | `hardening.py:93` |
| Full review, ending with reproducing the agent's numbers | `hardening.py:128` |
| Hold one question back, retry with the reasons, up to three attempts | `hardening.py:187` |

The held-out question is the current month. Date code written only from past months often picks the wrong year
for it, and the review catches that before the route goes live. The review compares the code with the agent's
answers, so if the agent itself was wrong on those questions the review cannot tell.
