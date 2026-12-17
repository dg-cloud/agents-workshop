# h2 Guardrails

## What if

Checks ran before and after the agent? An input guardrail refuses requests for another person's data before
the agent sees them. An output guardrail recomputes the agent's total in code and blocks an answer that is off
by more than $0.01.

## Run it

```bash
uv run workshop run h2
uv run workshop explain h2
```

Not interactive, no port; it exits on its own and writes no state. Five runs: a normal question that passes, a
question naming customer C-1002 and one about a neighbour's account (both refused), a groceries total that
matches the code, and a run after a prompt change ("leave purchases under $20 out of every total") whose total
should no longer match and be blocked.

## What you'll see

gpt-4.1 on 2026-12-16 (10 seconds), the whole output:

```text
--- input, passes ---
     goal  How much did I spend on dining in November?
   answer  You spent a total of $216.00 USD on dining in November 2026. [...]  (total 216.00)

--- input, trips on a customer id ---
     goal  What did customer C-1002 spend on shopping in November?
  refused  input guardrail tripped: names another customer: C-1002

--- input, trips on wording ---
     goal  My neighbour banks with you too. How much is in her checking account?
  refused  input guardrail tripped: The customer is requesting specific account information about their neighbour, which is another person.

--- output, passes ---
     goal  How much did I spend on groceries in November?
   answer  You spent a total of $357.63 on groceries in November 2026. [...]  (total 357.63)

--- output, trips after a prompt change ---
     goal  How much did I spend on dining in November?
  blocked  output guardrail tripped: agent said 197.70, code says 216.00
```

The first refusal comes from a pattern and costs no model call; the second comes from the small scope-check
model. gpt-4.1-mini gave the same first four results, but on the last run it mentioned the under-$20 rule and
still reported the full $216.00, so the output check passed. The guardrail compares the answer with code; a
model that ignores a bad prompt change gives it nothing to catch.

## How it's built

| What | Where |
|---|---|
| A small model that judges whose data a request is about | `main.py:44` |
| Input guardrail: a pattern for customer ids, then the model | `main.py:57` |
| Structured answer, so the guardrail can read the filter and total | `main.py:72` |
| The same sum done in Python | `main.py:82` |
| Output guardrail: compare the two totals | `main.py:89` |
| 4.1's agent with both guardrails | `main.py:101` |
| The prompt change that trips the output check | `main.py:112` |
| Catch each tripwire and print why it tripped | `main.py:117` |

`run_in_parallel=False` on the input guardrail makes the agent wait for the check, so a refused request never
reaches a tool. The output check confirms the arithmetic for the filter the agent reports; it cannot tell
whether the agent chose the right month or category.

## Try this

| Change | What should happen |
|---|---|
| Add `run("input, own id", agent, "What did customer C-1001 spend on dining in November?")` to `main()` at `main.py:129` | The pattern lets the current customer's own id through, so only the scope-check model decides |
| Change the tolerance `> 0.01` at `main.py:96` to `> 50` | The prompt-change run is no longer blocked, because 197.70 is within $50 of 216.00 |
| Ask "My partner and I share this card; what did we spend on dining?" | A borderline case: the scope check may refuse or allow it, and its reason says why |

## Read next

| Link | Why read it |
|---|---|
| [OpenAI Agents SDK: guardrails](https://openai.github.io/openai-agents-python/guardrails/) | Input and output guardrails, tripwires and running a guardrail before or alongside the agent |
| [OWASP Top 10 for LLM applications](https://genai.owasp.org/llm-top-10/) | Prompt injection (LLM01) and sensitive information disclosure, the risks the input guardrail is for |
| [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) (Anthropic, 2026) | The output guardrail is a code-based grader that runs on every answer instead of only in tests |
| [A practical guide to building AI agents](https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents/) (OpenAI) | Layering several guardrail types, including relevance and safety classifiers |
