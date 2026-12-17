"""What if it knew the bank's rules and remembered you? Knowledge and memory from scratch, on 1.3's loop.

The model only knows what is in the messages it is sent. Knowledge and memory are two ways of getting the
right text into those messages:

    knowledge   the bank's documents. A search tool finds the passages that match the question and
                returns them as a tool result. This is retrieval (the R in RAG).
    memory      short term: the conversation itself, the messages list, resent on every call.
                long term:  facts saved to a file by a `remember` tool, and written into the system
                prompt at the start of every new conversation.

The model's weights stay the same in both cases; only the text it is sent changes.
"""

import json
from pathlib import Path

from agent_workshop import bank
from agent_workshop.model import MODEL, client

MEMORY = Path(__file__).resolve().parent / "memory.json"


# ---- long-term memory: a file, a tool that writes it, and a prompt that reads it ----------------------


def remember(fact: str) -> str:
    facts = json.loads(MEMORY.read_text()) if MEMORY.exists() else []
    MEMORY.write_text(json.dumps(facts + [fact], indent=2))
    return "saved"


def system_prompt() -> str:
    # Built fresh for every conversation, so whatever was saved last time is in front of the model now.
    facts = json.loads(MEMORY.read_text()) if MEMORY.exists() else []
    known = "\n".join(f"- {f}" for f in facts) or "- nothing yet"
    return (
        f"You are the {bank.BANK} assistant. Today is {bank.TODAY}. Answer from the customer's data and "
        "the bank's documents using your tools. Cite documents as [title, date]. When the customer tells "
        f"you something worth keeping, call remember.\n\nWhat you remember about this customer:\n{known}"
    )


# ---- the tools: the Python functions, and the descriptions the model reads -------------------------

FUNCTIONS = {
    "get_transactions": bank.get_transactions,
    "search_policies": bank.search_policies,  # knowledge: keyword search over fixtures/bank/policies
    "remember": remember,  # memory: the write side
}


def describe(name: str, description: str, **params: str) -> dict:
    # Every parameter is a string. The first one is required (since, query, fact) and the rest are
    # optional, which is why `required` lists only list(params)[:1].
    properties = {p: {"type": "string", "description": d} for p, d in params.items()}
    return {"type": "function", "function": {"name": name, "description": description,
            "parameters": {"type": "object", "properties": properties, "required": list(params)[:1]}}}


TOOLS = [
    describe("get_transactions", "List the customer's transactions between two dates.",
             since="Start date, YYYY-MM-DD", until="End date, YYYY-MM-DD", category="Optional category"),
    describe("search_policies", "Search the bank's policies, card terms and fee schedules.",
             query="What to look for"),
    describe("remember", "Save a lasting fact or goal about the customer for future conversations.",
             fact="The fact, in one sentence"),
]


# ---- 1.3's loop, unchanged except that it looks the function up by name -----------------------------


def agent_turn(messages: list, max_steps: int = 6) -> str:
    llm = client()
    for _ in range(max_steps):
        message = llm.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS).choices[0].message
        messages.append(message)
        if not message.tool_calls:
            return message.content
        for call in message.tool_calls:
            args = json.loads(call.function.arguments)
            output = FUNCTIONS[call.function.name](**args)
            print(f"  step  {call.function.name}({args})\n        -> {output[:200]}")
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

    print("--- conversation 1 ---")
    conversation(
        "I'm saving for a house deposit: $40,000 by December 2027. Please keep that in mind.",
        "What did I just tell you my target was?",  # answered from the messages list, no tool needed
    )
    print(f"memory.json now holds: {MEMORY.read_text().strip() if MEMORY.exists() else 'nothing'}\n")

    print("--- conversation 2: a new messages list; only memory.json carried over ---")
    conversation("The Lisbon hotel charged me twice in November. By when can I dispute it, and how does "
                 "getting that money back affect my goal?")
