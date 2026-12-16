"""Research v1 over MCP: the agent discovers its tools from a server instead of importing them."""

import sys
from pathlib import Path

from agent_workshop.loop import show
from agent_workshop.loop import run_agent
from agent_workshop.mcp_tools import McpTools

QUESTION = "Which AI coding assistants changed pricing or plans since 2026-12-10?"
SERVER = Path(__file__).resolve().parent / "server.py"


def main() -> None:
    with McpTools(sys.executable, str(SERVER)) as tools:
        show("discover", ", ".join(t.name for t in tools))
        run_agent(QUESTION, tools)


if __name__ == "__main__":
    main()
