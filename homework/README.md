# Homework

Two examples to run after the session. Each builds on an agent from the workshop and adds one thing. Set up
the repo as in the [top README](../README.md#set-up) first.

| Id | Folder | What if | Run it | Interactive |
|---|---|---|---|---|
| h1 | [1_fraud_alert](1_fraud_alert/README.md) | An event started the agent, and a person approved the risky step? | `uv run workshop run h1` | Asks `approve? [y/N]` in a terminal |
| h2 | [2_guardrails](2_guardrails/README.md) | Checks ran before and after the agent? | `uv run workshop run h2` | No |

h1 starts from 5.1's Fraud agent; h2 starts from 4.1's agent. `uv run workshop explain h1` (or `h2`) prints
what each adds. Neither opens a port. h1 resets the bank's frozen cards at the start of each run. Recorded
results for both models are in [docs/results.md](../docs/results.md).

## Read next

| Link | Why read it |
|---|---|
| [OpenAI Agents SDK: human in the loop](https://openai.github.io/openai-agents-python/human_in_the_loop/) | Pausing a run for approval and resuming it, which h1 uses |
| [OpenAI Agents SDK: guardrails](https://openai.github.io/openai-agents-python/guardrails/) | Input and output guardrails and their tripwires, which h2 uses |
| [A practical guide to building AI agents](https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents/) (OpenAI) | Layered guardrails and when to hand control to a person |
