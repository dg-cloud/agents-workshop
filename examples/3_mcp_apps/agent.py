"""1.6's agent with its tools replaced by one MCP server: the same server VS Code and host/ use.

Building the agent starts nothing. MCPServerStdio only records how to start server.py; the child
process runs while main.py holds `async with server`.
"""

import os
import sys
from pathlib import Path

from agents.mcp import MCPServerStdio

from agent_workshop import bank
from agent_workshop.chapters import load

SERVER = Path(__file__).resolve().parent / "server.py"

# The MCP client starts the server with a minimal environment unless told otherwise; passing this
# process's environment lets settings such as WORKSHOP_BANK reach it, so the server and the agent name
# the same bank.
server = MCPServerStdio(
    params={"command": sys.executable, "args": [str(SERVER)], "env": dict(os.environ)},
    name=f"{bank.BANK} tools",
    # The tool list is fixed for the life of the process, so one tools/list is enough.
    cache_tools_list=True,
    # The default of 5 seconds can pass while the child process is still importing on a slow laptop.
    client_session_timeout_seconds=30,
)

base = load("1.6").agent

# The agent keeps its model and its rule about real data. Its own function tools go; it learns what
# exists by asking the server, so a tool added to server.py reaches this agent, VS Code and Claude at once.
agent = base.clone(
    instructions=base.instructions + (
        " For a month's spending, call show_spending: the customer may be looking at its card, so keep "
        "your answer to the totals and what stands out."
    ),
    tools=[],
    mcp_servers=[server],
)
