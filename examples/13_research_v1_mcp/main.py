"""Research v1 over MCP: the agent discovers its tools from a server instead of importing them."""

import asyncio
import sys
from pathlib import Path

from agents import Agent, Runner
from agents.mcp import MCPServerStdio

from agent_workshop.model import model
from agent_workshop.trace import print_run, show

QUESTION = "Which AI coding assistants changed pricing or plans since 2026-12-10?"
SERVER = Path(__file__).resolve().parent / "server.py"


async def main() -> None:
    async with MCPServerStdio(params={"command": sys.executable, "args": [str(SERVER)]}, name="market-data") as server:
        show("discover", ", ".join(t.name for t in await server.list_tools()))
        agent = Agent(
            name="Researcher",
            instructions="You research the AI coding assistant market. Use your tools; do not answer from memory.",
            mcp_servers=[server],  # no tools=[...]: the agent asks the server what it offers
            model=model(),
        )
        print_run(QUESTION, await Runner.run(agent, QUESTION))


if __name__ == "__main__":
    asyncio.run(main())
