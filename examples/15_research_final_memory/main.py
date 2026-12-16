"""Research final: tools, retrieval and memory that survives a fresh conversation."""

import sqlite3
from pathlib import Path

from agent_workshop import market
from agent_workshop.loop import run_agent, show
from agent_workshop.tools import tool

DB = Path(__file__).resolve().parent / "memory.sqlite"


def _db() -> sqlite3.Connection:
    con = sqlite3.connect(DB)
    con.execute("create table if not exists memory (key text primary key, value text, updated text default current_timestamp)")
    return con


def remember(key: str, value: str) -> str:
    """Save a lasting preference about the research, e.g. key 'focus'. Replaces any older value for the key."""
    with _db() as con:
        con.execute("insert into memory (key, value) values (?, ?) on conflict(key) do update set value = excluded.value, updated = current_timestamp", (key, value))
    return f"saved {key}"


def recall() -> str:
    """Load every saved research preference. Call this before starting any research."""
    rows = _db().execute("select key, value from memory order by key").fetchall()
    return "\n".join(f"{k}: {v}" for k, v in rows) or "nothing saved yet"


TOOLS = [tool(market.list_changes), tool(market.lookup_product), tool(market.search_docs), tool(remember), tool(recall)]
SYSTEM = "You research the AI coding assistant market for this user. Recall saved preferences first. Cite sources as [title, date]."


def main() -> None:
    DB.unlink(missing_ok=True)

    print("\n--- conversation 1 ---")
    run_agent("For all research from now on I only care about enterprise readiness: SSO, audit and data residency. Remember that.", TOOLS, SYSTEM)

    show("sqlite", recall())

    print("\n--- conversation 2: new messages list, nothing carried over except the database ---")
    run_agent("Give me this week's market brief, since 2026-12-10, in five bullets.", TOOLS, SYSTEM)


if __name__ == "__main__":
    main()
