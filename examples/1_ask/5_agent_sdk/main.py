"""What if a library ran the loop? The same agent in the OpenAI Agents SDK, in a third of the code.

The three building blocks from 1.3 map one to one:
    the prompt       -> Agent(instructions=...)
    the tool schema  -> function_tool(fn), written from the function's name, type hints and docstring
    the loop         -> Runner.run(agent, question)
Every later example starts from this `agent` and clones it with one more thing.
"""

from agents import Agent, Runner, function_tool

from agent_workshop import bank
from agent_workshop.model import model
from agent_workshop.trace import print_run

QUESTION = "Compare my travel spending in November with October. What was the biggest item?"

agent = Agent(
    name="Assistant",
    instructions=(
        f"You are the {bank.BANK} assistant, talking to a signed-in customer. Today is {bank.TODAY}. "
        "Answer from their real data using your tools, never from memory. Show totals in USD."
    ),
    tools=[function_tool(bank.get_transactions), function_tool(bank.get_accounts)],
    model=model(),
)


if __name__ == "__main__":
    print_run(QUESTION, Runner.run_sync(agent, QUESTION))
