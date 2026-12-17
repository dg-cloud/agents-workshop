"""What if it remembered your goals across conversations? 4.1's agent plus a remember tool and memory in its prompt.

Each run starts with an empty conversation, so anything the agent should carry over has to be stored
and put back. Here the store is a SQLite table, the write side is a `remember` tool the model calls, and
the read side is the instructions themselves: written as a function, they are rebuilt at the start of
every run with whatever is saved.
"""

import sqlite3
from pathlib import Path

from agents import Runner, function_tool

from agent_workshop.chapters import load
from agent_workshop.trace import print_run, show

DB = Path(__file__).resolve().parent / "memory.sqlite"


def _db() -> sqlite3.Connection:
    con = sqlite3.connect(DB)
    con.execute("create table if not exists memory (key text primary key, value text, updated text default current_timestamp)")
    return con


def remember(key: str, value: str) -> str:
    """Save a lasting fact or goal the customer wants kept, e.g. key 'savings_goal'. Replaces any older value."""
    with _db() as con:
        con.execute(
            "insert into memory (key, value) values (?, ?) "
            "on conflict(key) do update set value = excluded.value, updated = current_timestamp",
            (key, value),
        )
    return f"saved {key}"


def memories() -> str:
    rows = _db().execute("select key, value from memory order by key").fetchall()
    return "\n".join(f"- {k}: {v}" for k, v in rows) or "- nothing saved yet"


base = load("4.1").agent


def instructions(context, agent) -> str:
    # Runs at the start of every run, so saved memory is in the prompt before the model decides anything.
    # A "call recall first" tool is unreliable: smaller models skip it.
    return (
        f"{base.instructions}\n\nWhat you know about this customer from earlier conversations:\n{memories()}\n"
        "Relate every answer about money to these goals: say whether they are on track and what would help."
    )


agent = base.clone(instructions=instructions, tools=[*base.tools, function_tool(remember)])


def main() -> None:
    DB.unlink(missing_ok=True)

    print("\n--- conversation 1 ---")
    q1 = "I'm saving for a house deposit: $40,000 by December 2027. Keep that in mind from now on."
    print_run(q1, Runner.run_sync(agent, q1))
    show("sqlite", memories())

    print("\n--- conversation 2: a new run, nothing carried over except the database ---")
    q2 = "How did my spending look in November?"
    print_run(q2, Runner.run_sync(agent, q2))


if __name__ == "__main__":
    main()
