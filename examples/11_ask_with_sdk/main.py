"""The same agent in the OpenAI Agents SDK: Runner runs the loop from example 10, function_tool writes the description."""

from agents import Agent, Runner, function_tool

from agent_workshop import bank
from agent_workshop.model import model
from agent_workshop.trace import print_run

QUESTION = "What did I spend on travel last month, and what was the biggest item?"

agent = Agent(
    name="Assistant",
    instructions=(
        f"You are the {bank.BANK} assistant, talking to a signed-in customer. Today is {bank.TODAY}. "
        "Answer from their real data using your tools, never from memory. Show totals in USD."
    ),
    # Name, docstring and type hints become the tool description the model reads.
    tools=[function_tool(bank.get_transactions), function_tool(bank.get_accounts)],
    model=model(),
)


def main() -> None:
    print_run(QUESTION, Runner.run_sync(agent, QUESTION))


if __name__ == "__main__":
    main()
