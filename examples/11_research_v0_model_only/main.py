"""Research v0: the same agent in the Agents SDK, with no tools. It cannot know our private, this-week data."""

from agents import Agent, Runner

from agent_workshop.model import model
from agent_workshop.trace import print_run

QUESTION = "Which AI coding assistants changed pricing or plans since 2026-12-10?"

agent = Agent(
    name="Researcher",
    instructions="You research the AI coding assistant market.",
    model=model(),
)


def main() -> None:
    # Runner.run_sync is the loop from example 10. With no tools it runs once and stops.
    print_run(QUESTION, Runner.run_sync(agent, QUESTION))


if __name__ == "__main__":
    main()
