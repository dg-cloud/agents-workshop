"""What if the bank's agent could ask another bank's agent? 5.1's team, with a Disputes agent that talks A2A.

Some answers live at another company. Before opening a dispute, a bank wants to know whether the
merchant has already refunded the charge, and only the merchant's bank knows that. A2A (Agent2Agent) is
an open protocol for this case: the other side publishes an agent card at a well-known URL, and any
agent can send it a message and read the reply, without either side seeing the other's tools, prompts
or data.

Here the other bank is merchant_bank.py, started as a separate process. The Disputes agent gets one more
tool, ask_merchant_bank, which sends an A2A message and returns the reply as text.
"""

import json
import subprocess
import sys
import time
from pathlib import Path

import httpx
from a2a.client import ClientConfig, create_client
from a2a.helpers.proto_helpers import get_stream_response_text, new_text_message
from a2a.types.a2a_pb2 import Role, SendMessageRequest
from agents import Runner, function_tool

from agent_workshop import bank
from agent_workshop.chapters import load
from agent_workshop.trace import print_run, show

QUESTION = (
    "Streamly charged me $15.99 on December 9, but I cancelled my subscription on November 20. "
    "Can you get that money back?"
)
MERCHANT_BANK = "http://127.0.0.1:8768"
SERVER = Path(__file__).resolve().parent / "merchant_bank.py"


@function_tool
async def ask_merchant_bank(question: str) -> str:
    """Ask the merchant's bank (Meridian Merchant Services) a question in plain language, e.g. whether a
    merchant has already refunded a charge. Name the merchant, amount and charge date."""
    # The reply waits on the other bank's model call, which can take longer than httpx's 5s default.
    async with httpx.AsyncClient(timeout=60) as http:
        # create_client reads the agent card first, then talks to whatever endpoint and protocol it names.
        config = ClientConfig(streaming=False, httpx_client=http)
        async with await create_client(MERCHANT_BANK, config) as client:
            message = new_text_message(question, role=Role.ROLE_USER)
            request = SendMessageRequest(message=message)
            replies = [get_stream_response_text(r) async for r in client.send_message(request)]
    return "\n".join(replies)


team = load("5.1")
disputes = team.disputes.clone(
    instructions=team.disputes.instructions
    + " Before opening a dispute about a merchant charge, ask the merchant's bank whether a refund is "
    "already on its way. If it is, tell the customer the refund date and reference and do not open a "
    "dispute, because a dispute on a refunded charge is rejected.",
    tools=[*team.disputes.tools, ask_merchant_bank],
)
# The front desk is unchanged except that its Disputes handoff now points at the agent with the A2A tool.
agent = team.agent.clone(handoffs=[disputes, team.fraud])
# What `workshop explain 5.3` compares against; it matches each handoff to 5.1's by name, so it shows
# the Disputes agent's new tool and rule.
BASE = team.agent


def wait_for_card(server: subprocess.Popen, timeout: float = 20.0) -> dict:
    """Poll the agent card until the server answers; a process takes a moment to start listening."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if server.poll() is not None:  # it exited (a port in use, an import error): its output says why
            raise SystemExit(f"merchant bank exited with code {server.returncode} before it started listening")
        try:
            return httpx.get(f"{MERCHANT_BANK}/.well-known/agent-card.json", timeout=1).json()
        except httpx.HTTPError:
            time.sleep(0.3)
    raise SystemExit(f"merchant bank did not start within {timeout:.0f}s")


def main() -> None:
    bank.reset_state()
    # A separate process, standing in for another company's server with its own model calls.
    server = subprocess.Popen([sys.executable, str(SERVER)])
    try:
        card = wait_for_card(server)
        show("card", json.dumps(
            {k: card[k] for k in ("name", "description", "supportedInterfaces", "skills") if k in card}, indent=2
        ), limit=None)
        print()
        print_run(QUESTION, Runner.run_sync(agent, QUESTION))
        show("disputes", bank.list_disputes())
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == "__main__":
    main()
