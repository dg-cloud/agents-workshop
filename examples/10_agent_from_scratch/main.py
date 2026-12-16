"""An agent from scratch in one file: a prompt, a tool, and a loop. Nothing hidden."""

import json

import anthropic

client = anthropic.Anthropic()
MODEL = "claude-opus-5-5"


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
        "name": "list_changes",
        "description": "List product changes in the AI coding assistant market on or after a date.",
        "input_schema": {
            "type": "object",
            "properties": {"since": {"type": "string", "description": "Date as YYYY-MM-DD"}},
            "required": ["since"],
        },
    }
]


# 3. THE AGENT LOOP: ask the model, run any tool it asks for, give it the result, repeat until it answers.
def agent_turn(messages: list, max_steps: int = 5) -> None:
    for step in range(1, max_steps + 1):
        response = client.messages.create(
            model=MODEL, max_tokens=4000, system=SYSTEM, tools=TOOLS, messages=messages,
            output_config={"effort": "low"},
        )
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            print("ANSWER:", "".join(b.text for b in response.content if b.type == "text"))
            return

        results = []
        for block in response.content:
            if block.type == "tool_use":
                print(f"STEP {step}: model calls {block.name}({json.dumps(block.input)})")
                output = list_changes(**block.input)
                print(f"        tool returns:\n{output}\n")
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": output})
        messages.append({"role": "user", "content": results})

    print("Stopped: hit the step limit.")


# 4. THE CHAT: keep one conversation, add each thing you type, let the agent take its turn.
def chat() -> None:
    messages = []
    print("Chat with the agent (empty line to quit). Try: what changed since 2026-12-10?\n")
    while question := input("YOU: ").strip():
        messages.append({"role": "user", "content": question})
        agent_turn(messages)
        print()


if __name__ == "__main__":
    import sys

    if sys.stdin.isatty():
        chat()
    else:  # `workshop run --all` or piped input: answer one question and exit
        agent_turn([{"role": "user", "content": "What changed in AI coding assistant pricing or plans since 2026-12-10?"}])
