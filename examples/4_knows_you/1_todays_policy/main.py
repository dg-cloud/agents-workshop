"""What if it answered from the current policy and said which document it used? 1.6's agent plus policy search.

1.5 ranks passages in code and checks the citation. Here the ranking rules sit in the instructions, and
the search tool is the bank's. Newest current bank document wins, forum posts are unverified.

The bank's policies change: card terms v3 gave 60 days to dispute, v4 gives 120, and a forum post claims
30. A model trained last year cannot know which is current. Retrieval fixes that: one search tool over the
documents, and instructions that say how to weigh them (newest bank document wins, forums are unverified)
and to cite each claim so a person can check it.
"""

from agents import Runner, function_tool

from agent_workshop import bank
from agent_workshop.chapters import load
from agent_workshop.trace import print_run

QUESTION = "I think the Lisbon hotel charged me twice in November. Can I still dispute it, and by when?"

base = load("1.6").agent
agent = base.clone(
    instructions=base.instructions
    + " For questions about rules, fees or deadlines, search the policies and cite each claim as "
    "[title, date]. When documents disagree, follow the newest current document from the bank, say "
    "which ones conflict, and treat forum posts as unverified.",
    tools=[*base.tools, function_tool(bank.search_policies)],
)


def main() -> None:
    print_run(QUESTION, Runner.run_sync(agent, QUESTION))


if __name__ == "__main__":
    main()
