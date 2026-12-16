"""Research final: tools, retrieval and memory that survives a fresh conversation."""

import sqlite3
from pathlib import Path

from agents import Agent, Runner, function_tool

from agent_workshop import market
from agent_workshop.model import model
from agent_workshop.trace import print_run, show

DB = Path(__file__).resolve().parent / "memory.sqlite"


def _db() -> sqlite3.Connection:
    con = sqlite3.connect(DB)
    con.execute("create table if not exists memory (key text primary key, value text, updated text default current_timestamp)")
    return con


def remember(key: str, value: str) -> str:
    """Save a lasting preference about the research, e.g. key 'focus'. Replaces any older value for the key."""
    with _db() as con:
        con.execute(
            "insert into memory (key, value) values (?, ?) "
            "on conflict(key) do update set value = excluded.value, updated = current_timestamp",
            (key, value),
        )
    return f"saved {key}"


def recall() -> str:
    """Load every saved research preference. Call this before starting any research."""
    rows = _db().execute("select key, value from memory order by key").fetchall()
    return "\n".join(f"{k}: {v}" for k, v in rows) or "nothing saved yet"


def instructions(context, agent) -> str:
    # Runs at the start of every run, so saved memory is in the prompt before the model decides anything.
    # Relying on the model to call a recall tool first is unreliable: smaller models skip it.
    return (
        "You research the AI coding assistant market for this user. Cite sources as [title, date].\n"
        "Shape every answer around these saved preferences:\n" + recall()
    )


agent = Agent(
    name="Researcher",
    instructions=instructions,
    tools=[function_tool(f) for f in (market.list_changes, market.lookup_product, market.search_docs, remember)],
    model=model(),
)


def main() -> None:
    DB.unlink(missing_ok=True)

    print("\n--- conversation 1 ---")
    q1 = "For all research from now on I only care about enterprise readiness: SSO, audit and data residency. Remember that."
    print_run(q1, Runner.run_sync(agent, q1))

    show("sqlite", recall())

    print("\n--- conversation 2: a new run, nothing carried over except the database ---")
    q2 = "Give me this week's market brief, since 2026-12-10, in five bullets."
    print_run(q2, Runner.run_sync(agent, q2))


if __name__ == "__main__":
    main()
