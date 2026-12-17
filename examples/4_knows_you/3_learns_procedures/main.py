"""What if it learned the bank's procedures as it worked? 4.2's agent saves a correction as a skill and follows it next time.

Memory (4.2) keeps facts. A skill keeps a way of doing something: when the customer corrects how a task
was done, the agent writes the corrected steps to a SKILL.md file. Only each skill's name and one-line
description go into the prompt; the agent reads the full steps with `read_skill` when a task matches. This
is the open Agent Skills layout, one folder per skill.
"""

import re
import shutil
from pathlib import Path

from agents import Runner, function_tool

from agent_workshop import bank
from agent_workshop.chapters import load
from agent_workshop.trace import print_run, show

HERE = Path(__file__).resolve().parent
SKILLS = HERE / "skills"


def save_skill(name: str, description: str, steps: str) -> str:
    """Save how you completed a task as a reusable skill. name: short kebab-case; description: one
    line saying when to use it; steps: numbered markdown steps naming the tools to call."""
    slug = re.sub(r"[^a-z0-9-]", "-", name.lower()).strip("-")
    # One line, because the front matter is read line by line and each line goes into the prompt.
    description = " ".join(description.split())
    (SKILLS / slug).mkdir(parents=True, exist_ok=True)
    (SKILLS / slug / "SKILL.md").write_text(f"---\nname: {slug}\ndescription: {description}\n---\n\n{steps}\n")
    return f"saved skill {slug}"


def read_skill(name: str) -> str:
    """Read the full steps of a saved skill before doing a task it covers."""
    path = SKILLS / name / "SKILL.md"
    return path.read_text() if path.exists() else f"no skill named {name}"


def skill_index() -> str:
    # Only names and descriptions go in the prompt; the steps load on demand through read_skill.
    lines = []
    for path in sorted(SKILLS.glob("*/SKILL.md")):
        parts = path.read_text().split("---")
        front = parts[1] if len(parts) > 2 else ""
        # Lines without "key: value" (a hand edit, a wrapped description) are skipped and the rest of the file is still read.
        meta = dict(l.split(": ", 1) for l in front.strip().splitlines() if ": " in l)
        lines.append(f"- {meta.get('name', path.parent.name)}: {meta.get('description', '(no description)')}")
    return "\n".join(lines) or "- none yet"


base = load("4.2")
MEMORY_DB = base.DB


def instructions(context, agent) -> str:
    return (
        f"{base.instructions(context, agent)}\n\n"
        f"Saved skills:\n{skill_index()}\n"
        # Smaller models skip a soft "check your skills"; naming the exact first call makes it stick.
        "If the request matches a saved skill above, your first tool call must be read_skill with that "
        "skill's name, and every step it lists must be done before you answer. When the customer "
        "corrects how you did something, save the corrected procedure with save_skill."
    )


agent = base.agent.clone(
    instructions=instructions,
    tools=[*base.agent.tools, *(function_tool(f) for f in (bank.open_dispute, save_skill, read_skill))],
)


def main() -> None:
    shutil.rmtree(SKILLS, ignore_errors=True)
    # 4.2's memory is part of this agent's prompt, so a goal saved by an earlier 4.2 run would change
    # these answers. Starting without it keeps the demo the same on every run.
    MEMORY_DB.unlink(missing_ok=True)
    bank.reset_state()

    print("\n--- task 1: no skill yet ---")
    q1 = "Please dispute the duplicate Lisbon hotel charge from November."
    first = Runner.run_sync(agent, q1, max_turns=15)
    print_run(q1, first)

    print("\n--- the customer corrects it, in the same conversation ---")
    q2 = (
        "Thanks. For next time: before opening any dispute, check the deadline in the current card terms, "
        "tell me the last date I can dispute, and with a duplicate dispute only the extra copy. Save that "
        "as your procedure for any card dispute, not only duplicates."
    )
    print_run(q2, Runner.run_sync(agent, first.to_input_list() + [{"role": "user", "content": q2}], max_turns=15))
    for path in SKILLS.glob("*/SKILL.md"):
        show("skill", path.read_text(), limit=None)

    print("\n--- task 2: a different dispute, a brand-new conversation ---")
    q3 = "Streamly charged me on December 9 but I cancelled on November 20. Sort it out."
    print_run(q3, Runner.run_sync(agent, q3, max_turns=15))


if __name__ == "__main__":
    main()
