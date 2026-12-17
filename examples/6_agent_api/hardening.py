"""Turn a question the agent answers often into reviewed code.

The Hardener agent reads how the bank agent answered one kind of question (the questions, the tool calls
with their arguments, and the answers) and writes a Python function that does the same work with no model.
Generated code is untrusted until it passes the review below, in this order:

    1. it parses as Python
    2. at the top level it only imports and defines functions, so loading it runs nothing
    3. it imports a short list of standard modules, and uses the bank only through its read functions
    4. it calls nothing that runs, opens or reaches around code (exec, eval, open, dunder attributes,
       str.format, match patterns, attribute assignment, modules reached through other modules)
    5. it has a route path that is free, defines answer(), and its question pattern matches every
       recorded question
    6. it reproduces the numbers in the agent's earlier answers, question by question

The last recorded question is held back: the Hardener never sees it, so check 6 also tests the code on a
question it was not written for. Code that only fits the examples it was shown fails there.

A failed review goes back to the Hardener with the reasons. Code that fails three times is not used, and
that kind of question keeps going to the model.

These checks are a teaching deny-list. They block the escapes listed above, and the code then runs with
a short list of builtins and a read-only stand-in for the bank, but Python inside one process cannot be
fully sandboxed this way, and a determined author can find a path the list does not name. A real
deployment runs generated code in an isolated sandbox (a separate process or container with no network
and no credentials) and has a person review it before it serves traffic.
"""

from __future__ import annotations

import ast
import builtins
import importlib
import inspect
import re
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Callable

from agents import Agent, Runner
from pydantic import BaseModel, Field

from agent_workshop import bank
from agent_workshop.model import model
from agent_workshop.trace import BLUE, GREEN, show

# The generated code may read the bank and do date and text work. Nothing that writes, sends or spawns.
ALLOWED_MODULES = {"datetime", "calendar", "re", "json", "decimal"}
BANK_READS = {"get_transactions", "get_accounts", "TODAY", "BANK"}
BANNED_NAMES = {"exec", "eval", "compile", "open", "__import__", "globals", "locals", "vars",
                "getattr", "setattr", "delattr", "input", "breakpoint", "exit", "quit", "format"}
# str.format and format_map read attributes named inside the string ("{0.__class__}"), out of the
# reach of the attribute checks below.
BANNED_ATTRIBUTES = {"format", "format_map"}
# The only builtins the generated code gets when it runs. Everything else (open, type, object, ...) is
# a NameError.
SAFE_BUILTINS = {
    name: getattr(builtins, name)
    for name in ("abs", "all", "any", "bool", "dict", "enumerate", "filter", "float", "int", "isinstance",
                 "len", "list", "map", "max", "min", "range", "reversed", "round", "set", "sorted", "str",
                 "sum", "tuple", "zip", "ValueError", "KeyError", "IndexError", "TypeError", "Exception")
}
# What `bank` means inside generated code: the read functions and constants, and nothing else. Writes
# such as freeze_card and the module's CURRENT_CUSTOMER are not reachable through it.
READ_ONLY_BANK = SimpleNamespace(**{name: getattr(bank, name) for name in BANK_READS})
# Paths the service already serves; a generated route may not take one of them.
RESERVED_ROUTES = {"/", "/ask", "/log"}
ROUTE = re.compile(r"/[a-z][a-z0-9_-]*(/[a-z][a-z0-9_-]*)*")
# Each failed review goes back to the Hardener with the reasons, up to this many tries in all.
ATTEMPTS = 3
# Recorded questions kept from the Hardener and used only to test its code.
HELD_OUT = 1


class Proposal(BaseModel):
    route: str = Field(description="URL path for the new GET route: lowercase, e.g. /spending")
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
        "the query parameters as strings, makes the same calls through `bank` (already defined: do not "
        "import it), and returns {'total': <float>, 'answer': <one sentence for the customer>}. Spending is "
        "the sum of the negative amounts, shown as a positive number. Work out dates from bank.TODAY, never "
        "the system clock: a month name means the most recent such month on or before today. Name the "
        "parameters after what they hold, e.g. category and month.\n\n"
        "The code is reviewed before it runs. At the top level write only imports and `def answer`; put "
        "constants such as a month table inside the function. Import only datetime, calendar, re, json and "
        "decimal. Build strings with f-strings, never str.format. Do not use match statements, global, "
        "decorators, default argument values that call anything, names or attributes that start with an "
        "underscore, or assignments to attributes. Builtins are limited to the common ones (len, sum, "
        "float, int, str, round, sorted, min, max, range, enumerate and similar).\n\n"
        "Also give a regex with one named group per parameter that matches the recorded questions and "
        "others of the same kind, and a lowercase route path such as /spending.\n\n"
        f"Today is {bank.TODAY}. The bank tool the agent used, and a sample of the text it returns. Lines can "
        "end with a note in brackets that holds spaces and numbers, so read the amount as the number directly "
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


def _top_level(tree: ast.Module) -> list[str]:
    """Check 2: loading the code defines answer() and runs nothing else."""
    problems = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            continue  # a docstring
        if not isinstance(node, ast.FunctionDef):
            problems.append(f"runs `{ast.unparse(node).splitlines()[0]}` at load time")
            continue
        # Decorators, default values and annotations are evaluated when the def runs, before any test.
        loaded_now = [*node.decorator_list, *node.args.defaults, *node.args.kw_defaults, node.returns,
                      *(a.annotation for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs)]
        if node.decorator_list:
            problems.append(f"decorates {node.name}()")
        if any(isinstance(n, ast.Call) for part in loaded_now if part for n in ast.walk(part)):
            problems.append(f"calls something while defining {node.name}()")
    return problems


def _module_attribute(module: str, name: str) -> bool:
    """True when module.name is itself a module, such as calendar.sys: a way around the import list."""
    try:
        return inspect.ismodule(getattr(importlib.import_module(module), name, None))
    except ImportError:
        return True


def _static_review(tree: ast.Module) -> list[str]:
    """Checks 2 to 4: read the code without running it."""
    problems = _top_level(tree)
    modules: set[str] = set()
    parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                # An alias would hide a module from the attribute checks below, which look for its name.
                if alias.asname or alias.name not in ALLOWED_MODULES:
                    problems.append(f"imports {alias.name}" + (f" as {alias.asname}" if alias.asname else ""))
                modules.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            module, names = node.module or "", [a.name for a in node.names]
            if any(a.asname for a in node.names):
                problems.append(f"renames an import from {module}")
            elif module == "agent_workshop" and names == ["bank"]:
                pass  # allowed, and bound to the read-only bank when the code runs
            elif module not in ALLOWED_MODULES or "*" in names:
                problems.append(f"imports {', '.join(names)} from {module}")
            else:
                problems += [f"imports the module {module}.{n}" for n in names if _module_attribute(module, n)]
        elif isinstance(node, (ast.Match, ast.Global, ast.Nonlocal, ast.ClassDef, ast.AsyncFunctionDef)):
            # A match class pattern, case str(__class__=c), reads attributes without an Attribute node.
            problems.append(f"uses {type(node).__name__.lower()}")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and "__" in node.value:
            problems.append(f"has a string naming a dunder: {node.value!r}")
        elif isinstance(node, ast.Name):
            if node.id in BANNED_NAMES or node.id.startswith("__"):
                problems.append(f"uses {node.id}")
            # `bank` may appear only as bank.<read>; `b = bank` would let b carry it past this check.
            parent = parents.get(node)
            if node.id == "bank" and not (isinstance(parent, ast.Attribute) and parent.value is node):
                problems.append("uses bank other than as bank.<read function>")
        elif isinstance(node, ast.Attribute):
            # Dunder attributes (__class__, __globals__) are how sandboxed Python code usually escapes.
            if node.attr.startswith("_"):
                problems.append(f"reaches into .{node.attr}")
            if node.attr in BANNED_ATTRIBUTES:
                problems.append(f"uses .{node.attr}")
            # Assigning an attribute changes shared state: bank.CURRENT_CUSTOMER, decimal's context.
            if not isinstance(node.ctx, ast.Load):
                problems.append(f"assigns {ast.unparse(node)}")
            owner = ast.unparse(node.value)
            # bank.open_dispute or bank.freeze_card would let a cached route change a customer's account.
            if owner == "bank" and node.attr not in BANK_READS:
                problems.append(f"uses bank.{node.attr}, which is not a read")
            if owner in modules and _module_attribute(owner, node.attr):
                problems.append(f"reaches the module {owner}.{node.attr}")
    return list(dict.fromkeys(problems))


# date.strftime and datetime.strptime import these from C through the calling frame's __import__, so
# they arrive here although the code never names them. The static review still refuses `import time`.
STDLIB_LAZY_IMPORTS = {"time", "_strptime"}


def _guarded_import(name, globals=None, locals=None, fromlist=(), level=0):
    if name == "agent_workshop" and list(fromlist or ()) == ["bank"]:
        return SimpleNamespace(bank=READ_ONLY_BANK)
    if name not in ALLOWED_MODULES | STDLIB_LAZY_IMPORTS or level:
        raise ImportError(f"{name} is not allowed in generated code")
    return importlib.import_module(name)


def load_answer(tree: ast.Module) -> Callable[..., dict]:
    """Run reviewed code with a short list of builtins and the read-only bank, and return its answer()."""
    namespace: dict = {"__builtins__": {**SAFE_BUILTINS, "__import__": _guarded_import}, "bank": READ_ONLY_BANK}
    exec(compile(tree, "<hardened>", "exec"), namespace)
    return namespace["answer"]


def _numbers(text: str) -> list[float]:
    return [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*\.\d{2}", text)]


def review(
    proposal: Proposal, records: list, held_out: list, taken: set[str] = frozenset()
) -> tuple[Skill | None, list[tuple[str, bool, str]]]:
    """Run the six checks in order and stop at the first failure. `taken` holds route paths already
    served. Returns the skill and a check list."""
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
    if not check("imports and defs only, allowed imports and calls only", not problems, "; ".join(problems)):
        return None, checks

    route_problems = []
    if not ROUTE.fullmatch(proposal.route):
        route_problems.append(f"route {proposal.route!r} is not a lowercase path such as /spending")
    elif proposal.route in RESERVED_ROUTES | set(taken):
        route_problems.append(f"route {proposal.route} is already served")
    defines = any(isinstance(n, ast.FunctionDef) and n.name == "answer" for n in tree.body)
    try:
        pattern = re.compile(proposal.question_pattern, re.IGNORECASE)
        groups_ok = set(pattern.groupindex) == set(proposal.params)
    except re.error as error:
        check("defines answer() and a usable pattern", False, f"bad regex: {error}")
        return None, checks
    unmatched = [r.question for r in records if not pattern.fullmatch(r.question.strip())]
    problems = route_problems + ([] if defines else ["no answer() function"]) + (
        [] if groups_ok else [f"groups {sorted(pattern.groupindex)} differ from params {proposal.params}"]
    ) + [f"no match for {q!r}" for q in unmatched]
    if not check("free route, answer() and a pattern that matches", not problems, "; ".join(problems)):
        return None, checks

    # Only now is the code run, after the static checks have passed. It runs inside this process with
    # limited builtins and the read-only bank; the docstring above says why that falls short of a sandbox.
    try:
        skill = Skill(proposal.route, proposal.params, pattern, load_answer(tree), proposal.code)
    except Exception as error:  # generated code can fail in any way; the failure is the finding
        check("loads", False, repr(error))
        return None, checks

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


async def harden(records: list, taken: set[str] = frozenset()) -> Skill | None:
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
        skill, checks = review(proposal, shown, held_out, taken)
        for name, ok, detail in checks:
            show("review", f"{'pass' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""), GREEN if ok else BLUE)
        if skill:
            return skill
        # The reasons can name the held-out question, so after a retry it is no longer unseen.
        failed = "; ".join(f"{n}: {d}" for n, ok, d in checks if not ok)
        prompt += f"\n\nYour previous code:\n{proposal.code}\nIt failed review: {failed}. Fix it."
    show("review", f"rejected {ATTEMPTS} times; this kind of question stays with the model")
    return None
