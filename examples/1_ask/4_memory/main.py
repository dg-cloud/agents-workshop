"""What if it remembered you across conversations? 1.3's loop, plus a file the prompt reads.

The model only knows the messages it is sent. This conversation's messages are short-term memory:
they are resent on every call. Long-term memory is a file. A remember tool writes a fact, and the
next conversation builds its system prompt from that file. The model's weights do not change.
"""

import json
from pathlib import Path

from agent_workshop import bank
from agent_workshop.model import MODEL, client

MEMORY = Path(__file__).resolve().parent / "memory.json"

QUESTION = "What did I transfer to savings in November, and how does that leave my house deposit goal?"


def remember(fact: str) -> str:
    facts = json.loads(MEMORY.read_text()) if MEMORY.exists() else []
    MEMORY.write_text(json.dumps(facts + [fact], indent=2))
    return "saved"


def system_prompt() -> str:
    # Built fresh for every conversation, so a fact saved last time is in front of the model now.
    facts = json.loads(MEMORY.read_text()) if MEMORY.exists() else []
    known = "\n".join(f"- {f}" for f in facts) or "- nothing yet"
    return (
        f"You are the {bank.BANK} assistant. Today is {bank.TODAY}. Answer from the customer's data "
        "using your tools. When the customer tells you something worth keeping, call remember.\n\n"
        f"What you remember about this customer:\n{known}"
    )


# The category list is in the schema. A description that only says "optional" lets the model invent
# one, and the lookup comes back empty.
GET_TRANSACTIONS = {
    "type": "function",
    "function": {
        "name": "get_transactions",
        "description": "List the customer's transactions between two dates, optionally for one category "
        "(groceries, dining, travel, transport, shopping, subscriptions, bills, fees, income, transfer).",
        "parameters": {
            "type": "object",
            "properties": {
                "since": {"type": "string", "description": "Start date, YYYY-MM-DD"},
                "until": {"type": "string", "description": "End date, YYYY-MM-DD"},
                "category": {"type": "string"},
            },
            "required": ["since"],
        },
    },
}
REMEMBER = {
    "type": "function",
    "function": {
        "name": "remember",
        "description": "Save a lasting fact or goal about the customer for future conversations.",
        "parameters": {
            "type": "object",
            "properties": {"fact": {"type": "string", "description": "The fact, in one sentence"}},
            "required": ["fact"],
        },
    },
}
TOOLS = [GET_TRANSACTIONS, REMEMBER]
FUNCTIONS = {"get_transactions": bank.get_transactions, "remember": remember}


def agent_turn(messages: list, max_steps: int = 5) -> str:
    llm = client()
    for step in range(1, max_steps + 1):
        message = llm.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS).choices[0].message
        messages.append(message)
        if not message.tool_calls:
            return message.content
        for call in message.tool_calls:
            args = json.loads(call.function.arguments)
            print(f"STEP {step}: model calls {call.function.name}({args})")
            output = FUNCTIONS[call.function.name](**args)
            print(f"        tool returns:\n{output}\n")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": output})
    return "Stopped: hit the step limit."


def conversation(*questions: str) -> None:
    # Short-term memory is this list. A new conversation starts a new list; only the file carries over.
    messages = [{"role": "system", "content": system_prompt()}]
    for question in questions:
        print(f"YOU:    {question}")
        messages.append({"role": "user", "content": question})
        print(f"AGENT:  {agent_turn(messages)}\n")


if __name__ == "__main__":
    MEMORY.unlink(missing_ok=True)

    print("--- conversation 1: the messages list is the memory ---")
    conversation(
        "I'm saving for a house deposit: $40,000 by December 2027. Please keep that in mind.",
        "What did I just tell you my target was?",
    )
    print(f"memory.json now holds:\n{MEMORY.read_text().strip()}\n")

    print("--- conversation 2: a new messages list; only memory.json carried over ---")
    conversation(QUESTION)
