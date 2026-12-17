"""Another bank's agent, served over A2A: the bank that processes card payments for merchants.

It runs as its own process with its own model calls and its own data. The asking bank never sees that
data; it can only ask the agent questions in plain language and read the replies. Start it alone with

    uv run python examples/5_team/3_a2a/merchant_bank.py

and its agent card is at http://127.0.0.1:8768/.well-known/agent-card.json.
"""

import uvicorn
from a2a.helpers.proto_helpers import new_text_message
from a2a.server.agent_execution import AgentExecutor
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore
from a2a.types.a2a_pb2 import AgentCapabilities, AgentCard, AgentInterface, AgentSkill
from agents import Agent, Runner, function_tool
from starlette.applications import Starlette

from agent_workshop.model import model

NAME = "Meridian Merchant Services"
PORT = 8768
URL = f"http://127.0.0.1:{PORT}"

# The merchant bank's own records. In a real network this is a system the asking bank has no access to.
REFUNDS = [
    {"merchant": "Streamly", "amount": 15.99, "charged": "2026-12-09", "refund_issued": "2026-12-12",
     "reference": "RF-88213", "reason": "subscription cancelled on 2026-11-20, renewal charged in error"},
    {"merchant": "Gearloft Outdoor", "amount": 89.00, "charged": "2026-10-30", "refund_issued": "2026-11-02",
     "reference": "RF-87150", "reason": "item returned in store"},
]


def find_refund(merchant: str, amount: float) -> str:
    """Look up refunds this bank has issued for one merchant, matching the charge amount in USD."""
    hits = [r for r in REFUNDS if r["merchant"].lower() in merchant.lower() and abs(r["amount"] - amount) < 0.01]
    return str(hits) if hits else "no refund issued for that merchant and amount"


agent = Agent(
    name=NAME,
    instructions=(
        f"You are the agent of {NAME}, which processes card payments for merchants. Other banks ask you "
        "whether a merchant has already refunded a charge. Look it up with find_refund and answer in one or "
        "two sentences: whether a refund was issued, the date, the reference, and that it reaches the "
        "cardholder in 3 to 5 business days. Never share anything about other charges or customers."
    ),
    tools=[function_tool(find_refund)],
    model=model(),
)


class MerchantBankExecutor(AgentExecutor):
    """The bridge between A2A and the Agents SDK: each incoming message becomes one agent run."""

    async def execute(self, context, event_queue):
        result = await Runner.run(agent, context.get_user_input())
        await event_queue.enqueue_event(new_text_message(result.final_output))

    async def cancel(self, context, event_queue):
        pass


# The agent card is the public description other agents read before they call: who this is, where to
# send messages, which protocol, and what it can do. It plays the role an OpenAPI document plays for an API.
card = AgentCard(
    name=NAME,
    description="Answers card-issuing banks: has this merchant already refunded this charge?",
    version="1.0",
    # protocol_version tells the client which A2A version to speak; without it the client cannot pick one.
    supported_interfaces=[AgentInterface(protocol_binding="JSONRPC", protocol_version="1.0", url=URL + "/a2a")],
    capabilities=AgentCapabilities(streaming=False),
    default_input_modes=["text/plain"],
    default_output_modes=["text/plain"],
    skills=[
        AgentSkill(
            id="refund-status",
            name="Refund status",
            description="Whether a merchant has issued a refund for a charge, by merchant name and amount.",
            tags=["refunds", "disputes", "chargebacks"],
            examples=["Has Streamly refunded the $15.99 charge from 2026-12-09?"],
        )
    ],
)

handler = DefaultRequestHandler(agent_executor=MerchantBankExecutor(), task_store=InMemoryTaskStore(), agent_card=card)
app = Starlette(routes=[*create_agent_card_routes(card), *create_jsonrpc_routes(handler, "/a2a")])


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
