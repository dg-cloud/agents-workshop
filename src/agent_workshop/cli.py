"""The `workshop` command: list the examples, run one, or explain what one adds.

    uv run workshop list
    uv run workshop run 1.2
    uv run workshop explain 2
"""

from __future__ import annotations

import argparse
import difflib
import inspect
import re
import subprocess
import sys

from agent_workshop import chapters


def _list() -> None:
    examples = chapters.discover()
    width = max(len(e.id) for e in examples)
    headings = set()
    for example in examples:
        # Every stop gets a heading line: the stop folder's name, or the example's own for a one-example stop.
        parent = example.path.parent
        heading = parent.name if chapters.NUMBERED.match(parent.name) else example.path.name
        if example.id.startswith("h"):
            heading = "homework"
        if heading and heading not in headings:
            headings.add(heading)
            print(f"\n{heading.split('_', 1)[-1].replace('_', ' ')}")
        print(f"  {example.id:<{width}}  {example.summary}")


def _run(example_id: str) -> int:
    example = chapters.find(example_id)
    print(f"=== {example.id}  {example.summary}", flush=True)
    # The example's folder is the working directory, so files it writes (memory, skills) stay beside it.
    try:
        return subprocess.run([sys.executable, str(example.main)], cwd=example.path, check=False).returncode
    except KeyboardInterrupt:
        # Ctrl+C reaches the example too, which stops on its own; 130 is the shell's code for it.
        return 130


# ---- explain ---------------------------------------------------------------------------------------
# Reads the real Agent objects, so what it prints is what the code defines.


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?:])\s+", text) if s.strip()]


def _tool_names(agent) -> list[str]:
    names = [t.name for t in agent.tools]
    names += [f"{s.name} (MCP server)" for s in getattr(agent, "mcp_servers", [])]
    return names


def _handoff_names(agent) -> list[str]:
    return [getattr(h, "agent_name", None) or h.name for h in agent.handoffs]


def _describe_instructions(agent, base) -> list[str]:
    now, before = agent.instructions, base.instructions if base else None
    if callable(now):
        # Instructions written as a function are rebuilt on every run, which is how memory gets in.
        source = inspect.getsource(now).rstrip()
        return ["instructions are a function, built fresh for each run:", *("    " + l for l in source.splitlines())]
    if not isinstance(before, str):
        return ["instructions:", *("    " + s for s in _sentences(now or ""))]
    added = [s for s in _sentences(now) if s not in _sentences(before)]
    removed = [s for s in _sentences(before) if s not in _sentences(now)]
    lines = []
    if added:
        lines += ["instructions, added:", *("  + " + s for s in added)]
    if removed:
        lines += ["instructions, removed:", *("  - " + s for s in removed)]
    return lines or ["instructions: unchanged"]


def _describe_agent(agent, base, indent: str = "") -> list[str]:
    lines = [f"agent: {agent.name}" + (f" (from {base.name})" if base and base.name != agent.name else "")]
    lines += _describe_instructions(agent, base)
    tools, base_tools = _tool_names(agent), _tool_names(base) if base else []
    if new := [t for t in tools if t not in base_tools]:
        lines.append("tools, added: " + ", ".join(new))
    if kept := [t for t in tools if t in base_tools]:
        lines.append("tools, kept: " + ", ".join(kept))
    if gone := [t for t in base_tools if t not in tools]:
        lines.append("tools, removed: " + ", ".join(gone))
    if agent.handoffs:
        lines.append("hands off to: " + ", ".join(_handoff_names(agent)))
    if agent.input_guardrails or agent.output_guardrails:
        names = [g.get_name() for g in agent.input_guardrails + agent.output_guardrails]
        lines.append("guardrails: " + ", ".join(names))
    out = [indent + l for l in lines]
    # A specialist is compared with the one of the same name in the base, so a changed Disputes agent
    # shows only what changed.
    before = {getattr(h, "agent", h).name: getattr(h, "agent", h) for h in (base.handoffs if base else [])}
    for handoff in agent.handoffs:
        target = getattr(handoff, "agent", handoff)
        if hasattr(target, "instructions"):
            out += ["", *_describe_agent(target, before.get(target.name), indent + "    ")]
    return out


def _explain(example_id: str) -> None:
    example = chapters.find(example_id)
    print(f"{example.id}  {example.summary}\n")
    chapters.loaded.clear()
    module = chapters.load(example_id)
    agent = getattr(module, "agent", None)
    base_id = next((i for i in chapters.loaded[1:] if i != example_id), None)
    # An example whose agent was cloned from something other than the loaded example's `agent` (h1 starts
    # from 5.1's Fraud specialist) names that agent as BASE.
    base = getattr(module, "BASE", None) or (getattr(chapters.load(base_id), "agent", None) if base_id else None)

    if agent is None:
        # The first examples have no SDK agent; their docstring says what they show.
        doc = inspect.getdoc(module) or ""
        print("\n".join(doc.splitlines()[1:]).strip() or "(no agent object in this example)")
        return
    if base_id:
        print(f"builds on {base_id}\n")
    print("\n".join(_describe_agent(agent, base)))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="workshop", description="Run the workshop examples.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="list the examples in deck order")
    run = sub.add_parser("run", help="run one example, e.g. 1.2")
    run.add_argument("example")
    explain = sub.add_parser("explain", help="print what an example's agent adds to the one it builds on")
    explain.add_argument("example")
    args = parser.parse_args(argv)

    if args.command == "list":
        _list()
    elif args.command == "run":
        raise SystemExit(_run(args.example))
    else:
        _explain(args.example)


if __name__ == "__main__":
    main()
