# h2 Guardrails

## What if

Checks ran before and after the agent? An input guardrail refuses requests for another person's data before the
agent sees them. An output guardrail recomputes the agent's total in code and blocks an answer that is off by more
than $0.01.

## Run it

```
uv run workshop run h2
```

Five runs: a normal question that passes, a question naming customer C-1002 and one about a neighbour's account
(both refused), a groceries total that matches the code, and a run after a prompt change ("leave purchases under
$20 out of every total") whose total no longer matches and is blocked.

On gpt-4.1 the last run is blocked ("agent said 197.70, code says 216.00"). gpt-4.1-mini often ignores the
instruction when it adds up, so its total is right and the check passes, while its sentence still claims it
left small purchases out. The check reads the number only; checking the wording would need a second check.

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
reaches a tool. The output check confirms the arithmetic for the filter the agent reports; whether the agent chose
the right month or category is not something it can see.
