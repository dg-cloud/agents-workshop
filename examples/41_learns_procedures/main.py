"""What if it learned the bank's procedures as it worked? Example 40's agent writes a skill after a task, then uses it next time."""

import json
import re
import shutil
from pathlib import Path

from agents import Runner, function_tool

from agent_workshop.chapters import previous
from agent_workshop.trace import print_run, show

HERE = Path(__file__).resolve().parent
SKILLS = HERE / "skills"  # one folder per skill holding a SKILL.md, the open Agent Skills layout
DISPUTES = HERE / "disputes.json"


def open_dispute(transaction_id: str, reason: str) -> str:
    """Open a card dispute for one of the customer's transactions. Returns the dispute reference."""
    disputes = json.loads(DISPUTES.read_text()) if DISPUTES.exists() else []
    ref = f"D-{7001 + len(disputes)}"
    disputes.append({"ref": ref, "transaction": transaction_id, "reason": reason})
    DISPUTES.write_text(json.dumps(disputes, indent=2))
    return f"dispute {ref} opened for {transaction_id}"


def save_skill(name: str, description: str, steps: str) -> str:
    """Save how you completed a task as a reusable skill. name: short kebab-case; description: one
    line saying when to use it; steps: numbered markdown steps naming the tools to call."""
    slug = re.sub(r"[^a-z0-9-]", "-", name.lower()).strip("-")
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
        meta = dict(l.split(": ", 1) for l in path.read_text().split("---")[1].strip().splitlines())
        lines.append(f"- {meta['name']}: {meta['description']}")
    return "\n".join(lines) or "- none yet"


base = previous("40")


def instructions(context, agent) -> str:
    return (
        f"{base.instructions(context, agent)}\n\n"
        f"Saved skills:\n{skill_index()}\n"
        "If a saved skill matches the task, call read_skill first and follow it. If none matches and you "
        "complete a multi-step task, call save_skill with the steps you followed, so next time is faster."
    )


agent = base.agent.clone(
    instructions=instructions,
    tools=[*base.agent.tools, *(function_tool(f) for f in (open_dispute, save_skill, read_skill))],
)


def main() -> None:
    shutil.rmtree(SKILLS, ignore_errors=True)
    DISPUTES.unlink(missing_ok=True)

    print("\n--- task 1: no skill yet ---")
    q1 = "Please dispute the duplicate Lisbon hotel charge from November."
    print_run(q1, Runner.run_sync(agent, q1, max_turns=15))
    for path in SKILLS.glob("*/SKILL.md"):
        show("skill", path.read_text(), limit=None)

    print("\n--- task 2: a different dispute, new run ---")
    q2 = "Streamly charged me on December 9 but I cancelled on November 20. Sort it out."
    print_run(q2, Runner.run_sync(agent, q2, max_turns=15))


if __name__ == "__main__":
    main()
