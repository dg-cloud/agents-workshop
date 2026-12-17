# Stop 5: a team of agents

## What if

A team of agents handled it, instead of one agent with every tool and every rule?

Three examples, three ways for agents to work together:

| Id | Pattern | Who decides what runs next | README |
|---|---|---|---|
| 5.1 | Handoffs: a front desk passes the conversation to a Disputes or a Fraud specialist | The front desk model, by choosing a `transfer_to_<agent>` tool | [1_handoffs](1_handoffs/README.md) |
| 5.2 | Parallel writers: an Editor starts one Writer per section at once, then a check in code adds up the numbers | Code (`asyncio.gather`) runs the writers; the Editor model decides when | [2_parallel_writers](2_parallel_writers/README.md) |
| 5.3 | A2A: the Disputes agent asks another bank's agent, in a separate process, over the Agent2Agent protocol | The Disputes model calls a tool that sends one A2A message | [3_a2a](3_a2a/README.md) |

## Run it

```bash
uv run workshop run 5.1   # two questions, each routed to a specialist; exits on its own
uv run workshop run 5.2   # a page at http://localhost:8765 in a terminal; Ctrl+C to stop
uv run workshop run 5.3   # starts the merchant bank on port 8768, asks it, stops it
uv run workshop explain 5.3
```

5.1 and 5.3 reset the bank's disputes and frozen cards at start, so each run gives the same references. 5.2
shares port 8765 with stop 2; stop one before starting the other. Each sub-folder's README has the details,
a real run and what to change.

## Read next

| Link | Why read it |
|---|---|
| [OpenAI Agents SDK: agent orchestration](https://openai.github.io/openai-agents-python/multi_agent/) | Letting the model choose the flow (handoffs, agents as tools) against choosing it in code, as 5.2 does |
| [OpenAI Agents SDK: handoffs](https://openai.github.io/openai-agents-python/handoffs/) | How a handoff becomes a tool, and how to filter the history the specialist receives |
| [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) (Anthropic, 2024) | Routing, parallelization and orchestrator-workers, the three patterns in this stop |
| [A2A protocol specification](https://a2a-protocol.org/latest/specification/) | The protocol 5.3 speaks, including the agent card |
