"""An agent from scratch in one file: a prompt, a tool, and a loop. No agent framework, nothing hidden."""

import json
import sys

from agent_workshop.model import MODEL, client  # an OpenAI or Azure OpenAI client, nothing more

llm = client()


# 1. THE PROMPT: who the agent is and what it should do.
SYSTEM = "You are a research assistant. Use your tools to answer from real data, not memory."


# 2. A TOOL: an ordinary Python function...
def list_changes(since: str) -> str:
    changes = [
        ("2026-12-15", "Relay: Business plan now includes EU data residency"),
        ("2026-12-14", "Quill: added SSO and SCIM to the Team plan"),
        ("2026-12-11", "Forge: Pro price raised from $19 to $29/user/month"),
        ("2026-11-28", "Tessel: Cloud plan launched at $15/user/month"),
    ]
    return "\n".join(f"{date}  {text}" for date, text in changes if date >= since)


# ...plus a description the model reads to decide when to call it.
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_changes",
            "description": "List product changes in the AI coding assistant market on or after a date.",
            "parameters": {
                "type": "object",
                "properties": {"since": {"type": "string", "description": "Date as YYYY-MM-DD"}},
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
            output = list_changes(**args)
            print(f"        tool returns:\n{output}\n")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": output})

    print("Stopped: hit the step limit.")


# 4. THE CHAT: keep one conversation, add each thing you type, let the agent take its turn.
def chat() -> None:
    messages = [{"role": "system", "content": SYSTEM}]
    print("Chat with the agent (empty line to quit). Try: what changed since 2026-12-10?\n")
    while question := input("YOU: ").strip():
        messages.append({"role": "user", "content": question})
        agent_turn(messages)
        print()


if __name__ == "__main__":
    if sys.stdin.isatty():
        chat()
    else:  # `workshop run --all` or piped input: answer one question and exit
        agent_turn([
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": "What changed in AI coding assistant pricing or plans since 2026-12-10?"},
        ])
