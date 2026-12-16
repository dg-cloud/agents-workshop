"""Research v2: retrieval over a document corpus, with citations, where two sources disagree."""

from agents import Agent, Runner, function_tool

from agent_workshop import market
from agent_workshop.model import model
from agent_workshop.trace import print_run

QUESTION = "What does Forge Pro cost now, and should we trust last quarter's analyst note on it?"

agent = Agent(
    name="Researcher",
    instructions=(
        "You research the AI coding assistant market. Search the corpus before answering. "
        "Cite every claim as [title, date]. When sources disagree, prefer the newest primary source, "
        "say which ones conflict, and flag unverified sources."
    ),
    tools=[function_tool(market.search_docs)],
    model=model(),
)


def main() -> None:
    print_run(QUESTION, Runner.run_sync(agent, QUESTION))


if __name__ == "__main__":
    main()
