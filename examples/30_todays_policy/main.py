"""What if it answered from today's policy, not last year's, and said which document it used? Example 12's agent plus policy search."""

from agents import Runner, function_tool

from agent_workshop import bank
from agent_workshop.chapters import previous
from agent_workshop.trace import print_run

QUESTION = "I think the Lisbon hotel charged me twice in November. Can I still dispute it, and by when?"

base = previous("12").agent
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
