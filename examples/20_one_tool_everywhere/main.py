"""What if we wrote a tool once and every assistant could use it? Chapter 1's agent, with its tools served over MCP."""

import asyncio
import sys
from pathlib import Path

from agents import Runner
from agents.mcp import MCPServerStdio

from agent_workshop.chapters import previous
from agent_workshop.trace import print_run, show

QUESTION = "What did I spend on travel last month, and what was the biggest item?"
SERVER = Path(__file__).resolve().parent / "server.py"


async def main() -> None:
    async with MCPServerStdio(params={"command": sys.executable, "args": [str(SERVER)]}) as server:
        show("discover", ", ".join(t.name for t in await server.list_tools()))
        # Same agent as example 11. The only change: no tools of its own; it asks the server what exists.
        agent = previous("11").agent.clone(tools=[], mcp_servers=[server])
        print_run(QUESTION, await Runner.run(agent, QUESTION))


if __name__ == "__main__":
    asyncio.run(main())
