"""What if an event started the agent, and a person approved the risky step? 5.1's Fraud agent on a card event.

Every earlier example starts with a customer typing. Here nobody types: the card network reports a
charge, and the agent wakes up to judge it. Acting without a person in the conversation is where an agent
needs a brake, so freezing the card is marked needs_approval. When the model calls it, the run stops
before the tool runs and hands back the pending call. A person approves or rejects it, and the run
resumes from the saved state with the decision recorded.
"""

import json
import sys

from agents import Runner, function_tool

from agent_workshop import bank
from agent_workshop.chapters import load
from agent_workshop.trace import BLUE, print_run, show

# What a card network sends when a charge is authorised. This one is out of pattern for the customer:
# a large online purchase in a country their card has never been used in, at three in the morning.
EVENT = {
    "type": "card.authorization",
    "card": "CARD-1001-PRM",
    "merchant": "Voltis Electronics Online, Riga LV",
    "amount": 1849.00,
    "currency": "USD",
    "time": f"{bank.TODAY}T03:12:44",
    "channel": "card not present",
}

fraud = load("5.1").fraud
# The same freeze function as before; needs_approval makes the SDK pause the run instead of calling it.
freeze_with_approval = function_tool(bank.freeze_card, needs_approval=True)
# New instructions in place of 5.1's: that agent was talking to a customer, and this one is talking to nobody.
agent = fraud.clone(
    name="Fraud monitor",
    instructions=(
        f"You watch card activity for {bank.BANK}. Today is {bank.TODAY}. You are started by a card event, not "
        "by a customer, so there is nobody to ask. Compare the charge with the customer's last three months "
        "of transactions. If it is out of pattern, freeze the card and write the alert to send the customer: "
        "what was charged, why it looks wrong, and that the card is frozen. If the freeze is not approved, "
        "write the alert asking the customer to confirm the charge instead."
    ),
    tools=[t for t in fraud.tools if t.name != "freeze_card"] + [freeze_with_approval],
)
# What `workshop explain h1` compares against: 5.1's Fraud specialist, which this agent is cloned from.
BASE = fraud


def ask_person(item) -> bool:
    """Show the pending call to a person and return their decision."""
    show("approval", f"{item.name}({item.arguments})", BLUE)
    if not sys.stdin.isatty():
        # A workshop run with no terminal attached (CI, a recording) cannot wait for a keypress.
        show("approval", "no terminal attached, so approving automatically for this demo")
        return True
    return input("          approve? [y/N] ").strip().lower() == "y"


def main() -> None:
    bank.reset_state()
    trigger = "Card event received:\n" + json.dumps(EVENT, indent=2)
    show("event", json.dumps(EVENT), BLUE)
    result = Runner.run_sync(agent, trigger)

    # A run can stop several times, once for each batch of calls that needs a person.
    while result.interruptions:
        show("paused", f"{len(result.interruptions)} call(s) waiting for a person; nothing has run yet")
        state = result.to_state()
        for item in result.interruptions:
            if ask_person(item):
                state.approve(item)
            else:
                state.reject(item)
        result = Runner.run_sync(agent, state)
        show("resumed", "the run continued from the saved state")

    print_run(f"(no user message) {EVENT['merchant']} ${EVENT['amount']:.2f}", result)
    # Read the bank's saved state directly, so the result does not depend on what the model said it did.
    frozen = json.loads(bank.STATE.read_text())["frozen_cards"] if bank.STATE.exists() else []
    show("bank", f"frozen cards: {frozen}" if frozen else "no cards frozen")


if __name__ == "__main__":
    main()
