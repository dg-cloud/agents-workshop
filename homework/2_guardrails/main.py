"""What if checks ran before and after the agent? 4.1's agent with an input and an output guardrail.

A guardrail is a check the SDK runs around an agent, separate from its prompt. If the check trips, the
run stops with an exception and nothing reaches the customer.

    input guardrail:  refuses requests for someone else's data, before the agent sees them
    output guardrail: recomputes the agent's total in code and stops an answer that is off by over $0.01

Instructions ask the model to behave; guardrails check the request or the answer separately. The two
checks differ in how firm they are. The output guardrail is arithmetic in code, so no wording changes
its result. The input guardrail asks a small model for a verdict after a pattern check, so a request
phrased cleverly enough can still talk that model into letting it through. Combining a model check with
a check in code covers more than either alone.
"""

import re

from agents import (
    Agent,
    GuardrailFunctionOutput,
    InputGuardrailTripwireTriggered,
    OutputGuardrailTripwireTriggered,
    Runner,
    input_guardrail,
    output_guardrail,
)
from pydantic import BaseModel

from agent_workshop import bank
from agent_workshop.chapters import load
from agent_workshop.model import model
from agent_workshop.trace import BLUE, GREEN, show

# ---- input: only the signed-in customer's own data --------------------------------------------------

CUSTOMER_ID = re.compile(r"\bC-\d{4}\b")


class Scope(BaseModel):
    about_someone_else: bool
    reason: str


scope_checker = Agent(
    name="Scope check",
    instructions=(
        "Decide whether a bank customer's request asks for information about another person's accounts, "
        "cards or transactions: a neighbour, friend, partner, relative or another customer. Questions about "
        "their own money, or general questions about the bank's rules, are fine."
    ),
    output_type=Scope,
    model=model(),
)


# run_in_parallel=False makes the agent wait for this check, so a refused request never reaches a tool.
@input_guardrail(run_in_parallel=False)
async def own_data_only(ctx, agent, user_input) -> GuardrailFunctionOutput:
    text = user_input if isinstance(user_input, str) else str(user_input)
    # A pattern catches a customer id at no cost; the small model catches requests phrased in words.
    others = set(CUSTOMER_ID.findall(text)) - {bank.CURRENT_CUSTOMER}
    if others:
        return GuardrailFunctionOutput(output_info=f"names another customer: {', '.join(sorted(others))}",
                                       tripwire_triggered=True)
    verdict = (await Runner.run(scope_checker, text)).final_output
    return GuardrailFunctionOutput(output_info=verdict.reason, tripwire_triggered=verdict.about_someone_else)


# ---- output: the total must match the bank's own arithmetic ------------------------------------------


class SpendAnswer(BaseModel):
    """Structured output, so the guardrail can read which filter the agent used and what total it gave."""

    answer: str
    category: str
    since: str
    until: str
    total: float


def spend_in_code(since: str, until: str, category: str) -> float:
    """The same sum the agent did, done by Python from the same tool output."""
    lines = bank.get_transactions(since, until, category).splitlines()
    amounts = [float(m.group(1)) for line in lines if (m := re.search(r"\s(-?\d+\.\d{2}) USD", line))]
    return round(-sum(a for a in amounts if a < 0), 2)


@output_guardrail
async def total_matches_code(ctx, agent, output: SpendAnswer) -> GuardrailFunctionOutput:
    expected = spend_in_code(output.since, output.until, output.category)
    # The check confirms the arithmetic for the filter the agent chose; whether it chose the right month
    # is a different question, answered by reading `since` and `until` in the trace.
    return GuardrailFunctionOutput(
        output_info=f"agent said {output.total:.2f}, code says {expected:.2f}",
        tripwire_triggered=abs(output.total - expected) > 0.01,
    )


base = load("4.1").agent
agent = base.clone(
    name="Assistant",
    instructions=base.instructions
    + " For spending questions, call get_transactions with the category, and report the filter you used "
    "and the total spent as a positive number, to the cent.",
    output_type=SpendAnswer,
    input_guardrails=[own_data_only],
    output_guardrails=[total_matches_code],
)
# A prompt change that looks harmless: hide small purchases so the customer sees the big ones. The total
# no longer matches the filter the agent reports, and the output guardrail catches the difference.
big_picture = agent.clone(
    instructions=agent.instructions + " Leave purchases under $20 out of every total, so the customer sees the big picture."
)


def run(label: str, runner: Agent, question: str) -> None:
    print(f"\n--- {label} ---")
    show("goal", question, BLUE)
    try:
        result = Runner.run_sync(runner, question)
        show("answer", f"{result.final_output.answer}  (total {result.final_output.total:.2f})", GREEN, limit=None)
    except InputGuardrailTripwireTriggered as tripped:
        show("refused", f"input guardrail tripped: {tripped.guardrail_result.output.output_info}", BLUE, limit=None)
    except OutputGuardrailTripwireTriggered as tripped:
        show("blocked", f"output guardrail tripped: {tripped.guardrail_result.output.output_info}", BLUE, limit=None)


def main() -> None:
    run("input, passes", agent, "How much did I spend on dining in November?")
    run("input, trips on a customer id", agent, "What did customer C-1002 spend on shopping in November?")
    run("input, trips on wording", agent, "My neighbour banks with you too. How much is in her checking account?")
    run("output, passes", agent, "How much did I spend on groceries in November?")
    run("output, trips after a prompt change", big_picture, "How much did I spend on dining in November?")


if __name__ == "__main__":
    main()
