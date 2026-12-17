# h1 Fraud alert

## What if

An event started the agent, and a person approved the risky step? A card network reports an unusual charge.
The agent runs with no user message, compares the charge with three months of history, and asks to freeze the
card. The freeze waits for a person.

## Run it

```
uv run workshop run h1
```

In a terminal the script asks `approve? [y/N]`. Answer `n` to see the agent write a "please confirm this charge"
alert instead. With no terminal attached (piped output, CI) it approves automatically and prints a note saying so.

## How it's built

| What | Where |
|---|---|
| The card event that starts the run | `main.py:21` |
| `freeze_card` wrapped with `needs_approval=True` | `main.py:33` |
| 5.1's Fraud agent with new instructions and the guarded tool | `main.py:35` |
| Ask a person, or auto-approve without a terminal | `main.py:48` |
| Pause, save state, approve or reject, resume | `main.py:67` |

When the model calls a tool marked `needs_approval`, the run returns with `result.interruptions` set and the tool
not yet called. `result.to_state()` saves the run, `state.approve(item)` or `state.reject(item)` records the
decision, and `Runner.run_sync(agent, state)` carries on from there.

## Try next

- Approve automatically under $500 and ask a person above it: `needs_approval` also accepts a function.
- Save the state with `state.to_json()` and resume it in a later process, as an approval queue would.
