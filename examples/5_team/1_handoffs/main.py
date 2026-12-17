"""What if a team handled it? A front desk that hands the customer to a Disputes or a Fraud agent.

One agent with every tool and every rule gets harder to steer as it grows: the dispute rules sit next
to the fraud rules, and the model has to pick from a long tool list on every turn. A handoff splits the
work. The front desk keeps 4.1's agent and gains two handoffs; each specialist has a short prompt and
only the tools its job needs. When the front desk hands off, the specialist takes over the same
conversation and answers the customer itself.
"""

from agents import Agent, Runner, function_tool

from agent_workshop import bank
from agent_workshop.chapters import load
from agent_workshop.model import model
from agent_workshop.trace import print_run

QUESTIONS = [
    "I think the Lisbon hotel charged me twice in November. Can you sort it out?",
    "There are two charges from Gearloft Outdoor in November that I don't recognise. I've never shopped "
    "there, so I think someone has my card details.",
]

# Every specialist starts with the same facts as the front desk: who it talks to and what day it is.
# The handoff carries the conversation over, but not the front desk's instructions.
CONTEXT = (
    f"You work at {bank.BANK} and talk to a signed-in customer, who was passed to you by the front desk; "
    f"carry on the conversation without mentioning the transfer. Today is {bank.TODAY}. "
    "Answer from their real data using your tools, never from memory. Show amounts in USD."
)

disputes = Agent(
    name="Disputes",
    # The front desk reads this line when it decides where to send the customer.
    handoff_description="Charges the customer wants back: duplicates, wrong amounts, cancelled subscriptions.",
    instructions=CONTEXT
    + " You handle card disputes. First search the policies for the current dispute deadline and check "
    "the charge is still inside it, citing the document as [title, date]. Then find the exact transaction. "
    "For a duplicate charge, dispute only the extra copy and leave the original alone. "
    "Tell the customer the dispute reference and what happens next.",
    tools=[
        function_tool(bank.search_policies),
        function_tool(bank.get_transactions),
        function_tool(bank.open_dispute),
    ],
    model=model(),
)

fraud = Agent(
    name="Fraud",
    handoff_description="Charges the customer does not recognise, or a lost or stolen card.",
    instructions=CONTEXT
    + " You handle suspected fraud. Look at the recent transactions to find the charges the customer "
    "does not recognise, find their card with get_accounts, and freeze it so no new payments go through. "
    "Then list the suspicious charges and say the fraud team will contact them about a replacement card.",
    tools=[
        function_tool(bank.get_transactions),
        function_tool(bank.get_accounts),
        function_tool(bank.freeze_card),
    ],
    model=model(),
)

base = load("4.1").agent
# The front desk is 4.1's agent with a new name and two handoffs. The SDK turns each handoff into a
# tool named transfer_to_<agent>, so choosing a specialist is the same decision as choosing a tool.
agent = base.clone(
    name="Front desk",
    instructions=base.instructions
    + " Answer general questions yourself. Hand disputes about a charge to Disputes, and charges the "
    "customer does not recognise to Fraud, without answering those yourself.",
    handoffs=[disputes, fraud],
)


def main() -> None:
    # Disputes and freezes are saved to disk, so a second run would find the dispute already open.
    bank.reset_state()
    for question in QUESTIONS:
        print()
        print_run(question, Runner.run_sync(agent, question))


if __name__ == "__main__":
    main()
