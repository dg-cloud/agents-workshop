"""What if the bank's tools appeared in your assistant, with their own screens?

server.py publishes the bank's tools once over MCP. One of them, show_spending, also carries a
`ui://` screen: a host that speaks MCP Apps (VS Code Copilot, Claude, or host/ in this folder) draws
the spending card next to the chat, and the card's Dispute button calls open_dispute through the host.

This file is the agent's side. It discovers the tools, shows that show_spending carries
`_meta.ui.resourceUri`, and answers a question through the server. The agent has no screen, so it
reads the same result as text: one tool serves both kinds of client.
"""

import asyncio

from agents import Runner

from agent import agent, server
from agent_workshop.trace import print_run, show

QUESTION = "How did my November spending break down?"


async def main() -> None:
    async with server:
        for tool in await server.list_tools():
            ui = (tool.meta or {}).get("ui", {})
            screen = f"  _meta.ui.resourceUri = {ui['resourceUri']}" if ui.get("resourceUri") else ""
            show("discover", f"{tool.name}{screen}")
        print_run(QUESTION, await Runner.run(agent, QUESTION))


if __name__ == "__main__":
    asyncio.run(main())
