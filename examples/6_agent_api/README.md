# 6 Agent API

## What if

The agent was the API? One `POST /ask` endpoint answers anything with the agent and records the tool calls
behind each answer. When the same kind of question has come in four times, a Hardener agent writes a Python
function from three of them. The function is reviewed, including on the fourth question it never saw, and only
if it passes does it get its own route, which answers with no model call.

## Run it

```bash
uv run workshop run 6
uv run workshop explain 6
```

`workshop run 6` drives the service in-process, prints the steps below and exits. It opens no port. It prints,
in order: four spending questions answered by the model, the Hardener's code and every review check, the new
route called directly, and `/ask` sending a matching question to the route and a different question to the
model, with timings for each.

To serve it on port 8769 and send your own questions:

```bash
uv run python examples/6_agent_api/main.py --serve
```

```bash
curl -s http://127.0.0.1:8769/ask -H 'content-type: application/json' -d '{"question": "How much did I spend on dining in November?"}'
curl -s http://127.0.0.1:8769/log
```

Ask four questions of the same kind (same tools) to trigger the Hardener. Stop the server with Ctrl+C. Routes
and the log live in memory, so a restart starts from no routes. The server listens on 127.0.0.1 only.

## What you'll see

gpt-4.1 on 2026-12-16 (14 seconds). The first attempt fails review; the second passes, including on the
held-out December question:

```text
POST /ask  How much did I spend on dining in November?
    tools  [['get_transactions', {'since': '2026-11-01', 'until': '2026-11-30', 'category': 'dining'}]]
   answer  You spent a total of $216.00 on dining in November.  [model, 1.79s]
...
  service  4 questions answered with the same tools ('get_transactions',): asking the Hardener
 hardener  attempt 1: route GET /spending?category=&month=
...
   review  FAIL    {'category': 'dining', 'month': 'November'} -> 134.60  (agent said [216.0])
   review  FAIL    {'category': 'travel', 'month': 'November'} -> 0.00  (agent said [997.4])
 hardener  attempt 2: route GET /spending?category=&month=
...
   review  pass    {'category': 'dining', 'month': 'December'} -> 72.30  (held out)
   review  pass  reproduces the agent's earlier answers

--- the new route, called directly ---
GET /spending  category=shopping&month=November
   answer  You spent a total of $741.99 on Shopping in November 2026.  [GET /spending, 2.5ms, no model call]

--- /ask again: a matching question goes to the route, anything else to the model ---
POST /ask  How much did I spend on groceries in December?
   answer  You spent a total of $133.07 on Groceries in December 2026.  [GET /spending, 2.2ms, no model call]
POST /ask  Can I still dispute the duplicate Lisbon hotel charge?
   answer  Yes, you can still dispute the duplicate Lisbon hotel charge [...]  [model, 1.40s]

model answers took 1.17-1.79s each; the reviewed route answers in milliseconds.
```

Attempt 1 split each transaction line on spaces and read the wrong column whenever a line carried a note,
so it missed most travel and dining charges. The review caught it by comparing with the agent's answers.

Across five gpt-4.1 runs, three passed on the first attempt and one (run 1, above) on the second. One run was
rejected three times and added no route, so every question stayed with the model; its last rejection was an
`import time` that `main` now allows at run time (`hardening.py:212`). gpt-4.1-mini failed attempt 1 the same
way and passed attempt 2.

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

The held-out question is the current month. Date code written only from past months often picks the wrong
year for it, and the review catches that before the route goes live. The review compares the code with the
agent's answers, so if the agent itself was wrong on those questions the review cannot tell.

The static review is a teaching deny-list. It blocks the escapes it names (dunder attributes, `str.format`,
`match` patterns, modules reached through other modules, attribute assignment, code that runs at load time),
and the code then runs in this process with a short list of builtins. Someone who works at it can bypass
that. A real deployment runs generated code in an isolated sandbox with no network or credentials, and has a
person review it before it serves traffic.

## Try this

| Change | What should happen |
|---|---|
| Set `REPEATS_BEFORE_HARDENING` at `service.py:31` to 5 | Four questions are not enough; `workshop run 6` prints no Hardener step and every answer comes from the model |
| Set `ATTEMPTS` at `hardening.py:70` to 1 | A run like the one above stops after the failed first attempt and adds no route |
| With `--serve` running, ask four "What is my balance in checking?"-style questions | They share the `get_accounts` tool, so the Hardener is asked for a second route |

## Read next

| Link | Why read it |
|---|---|
| [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) (Anthropic, 2026) | Holding cases back and grading outputs in code, which is what the review does to generated functions |
| [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) (Anthropic, 2024) | Use an agent where the path is open-ended and plain code where it is fixed; this example moves questions from one to the other |
| [OWASP Top 10 for LLM applications](https://genai.owasp.org/llm-top-10/) | Excessive agency (LLM06) and the case for sandboxing model-written code |
| [OpenAI Agents SDK: results](https://openai.github.io/openai-agents-python/results/) | `new_items`, where the service reads the tool calls it logs |
