"""What if the model could look? One tool call: the model asks for data, the program fetches it, the model answers.

The model never touches the bank's systems. It writes a request ("call get_transactions with these
arguments"). The program decides whether to run it, runs it, and sends the result back as a new message.
That round trip is a tool call. An LLM can read data or change anything outside its reply only through one.
"""

import json

from agent_workshop import bank
from agent_workshop.model import MODEL, client

QUESTION = "What did I spend on travel last month?"

SYSTEM = f"You are the {bank.BANK} assistant. Today is {bank.TODAY}. Answer from the customer's real data."

# The tool, described in JSON Schema. The model reads the name and description to decide when to use it,
# and the parameters to decide what to pass. The function itself runs in this program, never in the model.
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


def ask(question: str) -> str:
    llm = client()
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]

    # Call 1: the model sees the tool and, instead of answering, asks for it.
    first = llm.chat.completions.create(model=MODEL, messages=messages, tools=[GET_TRANSACTIONS])
    request = first.choices[0].message
    if not request.tool_calls:
        return request.content
    call = request.tool_calls[0]
    args = json.loads(call.function.arguments)
    print(f"MODEL ASKS:  {call.function.name}({args})")

    # The program runs the real function. This is where permissions, logging and limits belong.
    result = bank.get_transactions(**args)
    print(f"TOOL RETURNS:\n{result}\n")

    # Call 2: the request and its result go back into the conversation, and the model answers from them.
    messages += [request, {"role": "tool", "tool_call_id": call.id, "content": result}]
    second = llm.chat.completions.create(model=MODEL, messages=messages, tools=[GET_TRANSACTIONS])
    return second.choices[0].message.content


if __name__ == "__main__":
    print("YOU:        ", QUESTION)
    print("ANSWER:     ", ask(QUESTION))
    print("\nThat was one tool call. A question that needs two lookups needs a loop: 1.3.")
