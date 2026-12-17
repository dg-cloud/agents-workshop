"""Turn a question the agent answers often into reviewed code.

The Hardener agent reads how the bank agent answered one kind of question (the questions, the tool calls
with their arguments, and the answers) and writes a Python function that does the same work with no model.
Generated code is untrusted until it passes the review below, in this order:

    1. it parses as Python
    2. it imports only the bank's read functions and a short list of standard modules
    3. it calls nothing that runs, opens or reaches around code (exec, eval, open, dunder attributes)
    4. it defines answer(), and its question pattern matches every recorded question
    5. it reproduces the numbers in the agent's earlier answers, question by question

The last recorded question is held back: the Hardener never sees it, so check 5 also tests the code on a
question it was not written for. Code that only fits the examples it was shown fails there.

A failed review goes back to the Hardener with the reasons. Code that fails three times is not used, and
that kind of question keeps going to the model.
"""

from __future__ import annotations

import ast
import inspect
import re
from dataclasses import dataclass
from typing import Callable

from agents import Agent, Runner
from pydantic import BaseModel, Field

from agent_workshop import bank
from agent_workshop.model import model
from agent_workshop.trace import BLUE, GREEN, show

# The generated code may read the bank and do date and text work. Nothing that writes, sends or spawns.
ALLOWED_MODULES = {"datetime", "calendar", "re", "json", "decimal", "agent_workshop.bank"}
BANK_READS = {"get_transactions", "get_accounts", "TODAY", "BANK"}
BANNED_NAMES = {"exec", "eval", "compile", "open", "__import__", "globals", "locals", "vars",
                "getattr", "setattr", "delattr", "input", "breakpoint", "exit", "quit"}
# Each failed review goes back to the Hardener with the reasons, up to this many tries in all.
ATTEMPTS = 3
# Recorded questions kept from the Hardener and used only to test its code.
HELD_OUT = 1


class Proposal(BaseModel):
    route: str = Field(description="URL path for the new GET route, e.g. /spend")
    params: list[str] = Field(description="Query parameter names, also the keyword arguments of answer()")
    question_pattern: str = Field(
        description="Python regex with one named group per param, matched case-insensitively against the whole question"
    )
    code: str = Field(description="Python source defining answer(**params) -> dict with 'total' (float) and 'answer' (str)")


hardener = Agent(
    name="Hardener",
    instructions=(
        "You turn a question an agent answers often into a plain Python function. You get the questions, the "
        "tool calls the agent made with their arguments, and its answers. Write `def answer(...)` that takes "
        "the query parameters as strings, makes the same calls through `from agent_workshop import bank`, and "
        "returns {'total': <float>, 'answer': <one sentence for the customer>}. Spending is the sum of the "
        "negative amounts, shown as a positive number. Work out dates from bank.TODAY, never the system clock: "
        "a month name means the most recent such month on or before today. Import only datetime, calendar, re, "
        "json and decimal besides bank. Also give a regex with one named group per parameter that matches the "
        "recorded questions and others of the same kind.\n\n"
        f"Today is {bank.TODAY}. The bank tool the agent used, and a sample of the text it returns. Lines can "
        "end with a note in brackets that holds spaces and numbers, so read the amount as the number just "
        "before the currency code, not by column position.\n\n"
        + inspect.getsource(bank.get_transactions)
        + "\nSample output:\n"
        + bank.get_transactions("2026-11-01", "2026-11-05")
    ),
    output_type=Proposal,
    model=model(),
)


@dataclass
class Skill:
    """A reviewed function with its route and the pattern that sends /ask questions to it."""

    route: str
    params: list[str]
    pattern: re.Pattern
    answer: Callable[..., dict]
    code: str

    def match(self, question: str) -> dict | None:
        found = self.pattern.fullmatch(question.strip())
        return found.groupdict() if found else None


def _static_review(tree: ast.AST) -> list[str]:
    """Checks 2 and 3: read the code without running it."""
    problems = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            problems += [f"imports {a.name}" for a in node.names if a.name not in ALLOWED_MODULES]
            # `import agent_workshop.bank as b` would hide the bank from the bank.<name> check below.
            problems += [f"renames {a.name}" for a in node.names if a.asname and "bank" in a.name]
        elif isinstance(node, ast.ImportFrom):
            module, names = node.module or "", {a.name for a in node.names}
            if module.startswith("agent_workshop") and any(a.asname for a in node.names):
                problems.append(f"renames an import from {module}")
            elif module == "agent_workshop":
                if names != {"bank"}:
                    problems.append(f"imports {', '.join(sorted(names))} from agent_workshop")
            elif module == "agent_workshop.bank":
                problems += [f"imports bank.{n}, which is not a read" for n in sorted(names - BANK_READS)]
            elif module not in ALLOWED_MODULES:
                problems.append(f"imports from {module}")
        elif isinstance(node, ast.Name) and (node.id in BANNED_NAMES or node.id.startswith("__")):
            problems.append(f"uses {node.id}")
        elif isinstance(node, ast.Attribute):
            # Dunder attributes (__class__, __globals__) are how sandboxed Python code usually escapes.
            if node.attr.startswith("_"):
                problems.append(f"reaches into .{node.attr}")
            # bank.open_dispute or bank.freeze_card would let a cached route change a customer's account.
            if ast.unparse(node.value) in ("bank", "agent_workshop.bank") and node.attr not in BANK_READS:
                problems.append(f"calls bank.{node.attr}, which is not a read")
    return problems


def _numbers(text: str) -> list[float]:
    return [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*\.\d{2}", text)]


def review(proposal: Proposal, records: list, held_out: list) -> tuple[Skill | None, list[tuple[str, bool, str]]]:
    """Run the five checks in order and stop at the first failure. Returns the skill and a check list."""
    records = records + held_out
    checks: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str = "") -> bool:
        checks.append((name, ok, detail))
        return ok

    try:
        tree = ast.parse(proposal.code)
    except SyntaxError as error:
        check("parses", False, str(error))
        return None, checks
    check("parses", True)

    problems = _static_review(tree)
    if not check("allowed imports and calls only", not problems, "; ".join(problems)):
        return None, checks

    defines = any(isinstance(n, ast.FunctionDef) and n.name == "answer" for n in tree.body)
    try:
        pattern = re.compile(proposal.question_pattern, re.IGNORECASE)
        groups_ok = set(pattern.groupindex) == set(proposal.params)
    except re.error as error:
        check("defines answer() and a usable pattern", False, f"bad regex: {error}")
        return None, checks
    unmatched = [r.question for r in records if not pattern.fullmatch(r.question.strip())]
    problems = ([] if defines else ["no answer() function"]) + (
        [] if groups_ok else [f"groups {sorted(pattern.groupindex)} differ from params {proposal.params}"]
    ) + [f"no match for {q!r}" for q in unmatched]
    if not check("defines answer() and a pattern that matches", not problems, "; ".join(problems)):
        return None, checks

    # Only now is the code run, after the static checks have passed. It runs inside this process, so the
    # static checks are the whole guard here; a production service would run it in a locked-down sandbox.
    namespace: dict = {}
    exec(compile(tree, "<hardened>", "exec"), namespace)
    skill = Skill(proposal.route, proposal.params, pattern, namespace["answer"], proposal.code)

    mismatches = []
    for record in records:
        params = skill.match(record.question)
        try:
            total = float(skill.answer(**params)["total"])
        except Exception as error:  # generated code can fail in any way; the failure is the finding
            mismatches.append(f"{record.question!r} raised {error!r}")
            continue
        expected = _numbers(record.answer)
        ok = any(abs(total - n) <= 0.01 for n in expected)
        label = f"  {params} -> {total:.2f}" + ("  (held out)" if record in held_out else "")
        checks.append((label, ok, "" if ok else f"agent said {expected}"))
        if not ok:
            mismatches.append(f"{record.question!r}: code gives {total:.2f}, the agent's answer has {expected}")
    if not check("reproduces the agent's earlier answers", not mismatches, "; ".join(mismatches)):
        return None, checks
    return skill, checks


async def harden(records: list) -> Skill | None:
    """Ask the Hardener for code, review it, and send it back with the reasons while attempts remain."""
    shown, held_out = records[:-HELD_OUT], records[-HELD_OUT:]
    examples = "\n\n".join(
        f"question: {r.question}\ntool calls: {r.calls}\nanswer: {r.answer}" for r in shown
    )
    prompt = f"Questions of this kind come in often. Write the function.\n\n{examples}"
    for attempt in range(1, ATTEMPTS + 1):
        proposal = (await Runner.run(hardener, prompt)).final_output
        show("hardener", f"attempt {attempt}: route GET {proposal.route}?{'&'.join(p + '=' for p in proposal.params)}", BLUE)
        show("pattern", proposal.question_pattern)
        show("code", "\n" + proposal.code, limit=None)
        skill, checks = review(proposal, shown, held_out)
        for name, ok, detail in checks:
            show("review", f"{'pass' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""), GREEN if ok else BLUE)
        if skill:
            return skill
        # The reasons can name the held-out question, so after a retry it is no longer unseen.
        failed = "; ".join(f"{n}: {d}" for n, ok, d in checks if not ok)
        prompt += f"\n\nYour previous code:\n{proposal.code}\nIt failed review: {failed}. Fix it."
    show("review", f"rejected {ATTEMPTS} times; this kind of question stays with the model")
    return None
