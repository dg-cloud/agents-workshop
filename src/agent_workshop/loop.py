"""The agent loop every example uses: decide, act, observe, repeat or stop."""

from __future__ import annotations

import json

from agent_workshop.model import ask
from agent_workshop.tools import Tool

GREY, BLUE, GREEN, RED, RESET = "\033[90m", "\033[94m", "\033[92m", "\033[91m", "\033[0m"


def show(label: str, text: str, colour: str = GREY) -> None:
    text = text if len(text) < 400 else text[:400] + " ..."
    print(f"{colour}{label:>9}{RESET}  {text}", flush=True)


def run_agent(goal: str, tools: list[Tool] = (), system: str | None = None, max_steps: int = 8) -> str:
    by_name = {t.name: t for t in tools}
    messages: list = [{"role": "user", "content": goal}]
    show("goal", goal, BLUE)

    for step in range(1, max_steps + 1):
        response = ask(messages, [t.spec() for t in tools], system)        # decide
        messages.append({"role": "assistant", "content": response.content})
        calls = [b for b in response.content if b.type == "tool_use"]

        if not calls:                                                     # stop
            answer = "".join(b.text for b in response.content if b.type == "text")
            if response.stop_reason == "refusal":
                answer = answer or "(the model declined this request)"
            show("answer", answer, GREEN)
            return answer

        results = []
        for call in calls:                                                # act
            show(f"step {step}", f"{call.name}({json.dumps(call.input)})", BLUE)
            try:
                output, is_error = str(by_name[call.name].call(call.input)), False
            except Exception as exc:  # the model sees the error and can try something else
                output, is_error = f"error: {exc}", True
            show("observe", output, RED if is_error else GREY)          # observe
            results.append({"type": "tool_result", "tool_use_id": call.id, "content": output, "is_error": is_error})
        messages.append({"role": "user", "content": results})

    show("stopped", f"step limit of {max_steps} reached", RED)
    return ""
