"""Research v1: two ordinary Python functions become tools, and the loop starts to loop."""

from agents import Agent, Runner, function_tool

from agent_workshop import market
from agent_workshop.model import model
from agent_workshop.trace import print_run

QUESTION = "Which AI coding assistants changed pricing or plans since 2026-12-10?"

agent = Agent(
    name="Researcher",
    instructions="You research the AI coding assistant market. Use your tools; do not answer from memory.",
    # Live-code moment: this line is the whole change from v0. Name, docstring and type hints become the tool.
    tools=[function_tool(market.list_changes), function_tool(market.lookup_product)],
    model=model(),
)


def main() -> None:
    print_run(QUESTION, Runner.run_sync(agent, QUESTION))


if __name__ == "__main__":
    main()
