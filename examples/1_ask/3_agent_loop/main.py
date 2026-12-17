"""What if it kept going until the question was answered? The agent loop, from scratch, with a chat.

1.2 made exactly one tool call. Real questions need a varying number ("compare November with October" is
two lookups), so the tool call goes in a loop: ask the model, run what it asks for, repeat until it
answers in words. That loop, plus a prompt and tools, is what people mean by an agent. This file uses
no agent framework.
"""

import json
import sys

from agent_workshop import bank  # the fictional bank's data; get_transactions reads a JSON file
from agent_workshop.model import MODEL, client  # an OpenAI or Azure OpenAI client with no agent features

llm = client()


# 1. THE PROMPT: who the agent is and what it should do.
SYSTEM = (
    f"You are the {bank.BANK} assistant, talking to a signed-in customer. Today is {bank.TODAY}. "
    "Answer from their real transactions using your tool, never from memory. Show totals in USD."
)


# 2. A TOOL: an ordinary Python function (bank.get_transactions)...
# ...plus a description the model reads to decide when, and how, to call it.
TOOLS = [
    {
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
]


# 3. THE AGENT LOOP: ask the model, run any tool it asks for, give it the result, repeat until it answers.
def agent_turn(messages: list, max_steps: int = 5) -> None:
    for step in range(1, max_steps + 1):
        response = llm.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS)
        message = response.choices[0].message
        messages.append(message)

        if not message.tool_calls:
            print("ANSWER:", message.content)
            return

        for call in message.tool_calls:
            args = json.loads(call.function.arguments)
            print(f"STEP {step}: model calls {call.function.name}({args})")
            output = bank.get_transactions(**args)
            print(f"        tool returns:\n{output}\n")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": output})

    print("Stopped: hit the step limit.")


# 4. THE CHAT: keep one conversation, add each thing you type, let the agent take its turn.
def chat() -> None:
    messages = [{"role": "system", "content": SYSTEM}]
    print(f"Chat with the {bank.BANK} assistant (empty line to quit). Try: what did I spend on travel last month?\n")
    while question := input("YOU: ").strip():
        messages.append({"role": "user", "content": question})
        agent_turn(messages)
        print()


if __name__ == "__main__":
    if sys.stdin.isatty():
        chat()
    else:  # piped input, no terminal: answer one question and exit
        agent_turn([
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": "What did I spend on travel last month?"},
        ])
