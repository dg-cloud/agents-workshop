"""Print what happened inside a run, step by step, so the room can read the agent loop."""

from __future__ import annotations

import ast

from agents import ItemHelpers, RunResult

GREY, BLUE, GREEN, RESET = "\033[90m", "\033[94m", "\033[92m", "\033[0m"


def show(label: str, text: str, colour: str = GREY, limit: int | None = 400) -> None:
    text = text if limit is None or len(text) < limit else text[:limit] + " ..."
    print(f"{colour}{label:>9}{RESET}  {text}", flush=True)


def _text(output: object) -> str:
    # MCP tools return content blocks ({"type": "text", "text": ...}); local tools return plain strings.
    if isinstance(output, str) and output.startswith("{'type'"):
        output = ast.literal_eval(output)
    if isinstance(output, dict) and "text" in output:
        return output["text"]
    if isinstance(output, list):
        return "\n".join(_text(o) for o in output)
    return str(output)


def print_run(question: str, result: RunResult) -> None:
    show("goal", question, BLUE)
    # Each line names its agent only when more than one agent took part, since one agent's name adds nothing.
    team = len({item.agent.name for item in result.new_items}) > 1
    step = 0
    for item in result.new_items:
        who = f"[{item.agent.name}] " if team else ""
        if item.type == "tool_call_item":
            step += 1
            show(f"step {step}", f"{who}{item.raw_item.name}({item.raw_item.arguments})", BLUE)
        elif item.type == "tool_call_output_item":
            show("observe", who + _text(item.output))
        elif item.type == "handoff_output_item":
            show("handoff", f"{item.source_agent.name} -> {item.target_agent.name}", BLUE)
    who = f"[{result.last_agent.name}] " if team else ""
    show("answer", who + str(result.final_output), GREEN, limit=None)
