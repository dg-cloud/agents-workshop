"""Research v2: retrieval over a document corpus, with citations, where two sources disagree."""

from agent_workshop import market
from agent_workshop.loop import run_agent
from agent_workshop.tools import tool

QUESTION = "What does Forge Pro cost now, and should we trust last quarter's analyst note on it?"

SYSTEM = (
    "You research the AI coding assistant market. Search the corpus before answering. "
    "Cite every claim as [title, date]. When sources disagree, prefer the newest primary source, "
    "say which ones conflict, and flag unverified sources."
)


def main() -> None:
    run_agent(QUESTION, [tool(market.search_docs)], SYSTEM)


if __name__ == "__main__":
    main()
