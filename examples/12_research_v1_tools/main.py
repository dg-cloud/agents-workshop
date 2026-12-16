"""Research v1: two ordinary Python functions become tools, and the loop starts to loop."""

from agent_workshop import market
from agent_workshop.loop import run_agent
from agent_workshop.tools import tool

QUESTION = "Which AI coding assistants changed pricing or plans since 2026-12-10?"

# Live-code moment: these two lines are the whole change from v0.
TOOLS = [tool(market.list_changes), tool(market.lookup_product)]


def main() -> None:
    run_agent(QUESTION, TOOLS)


if __name__ == "__main__":
    main()
