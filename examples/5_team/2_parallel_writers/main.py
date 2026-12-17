"""What if several writers drafted at once, and a checker added up the numbers?

The Studio agent from stop 2 becomes an Editor with two new tools:
    draft_sections(headings)  starts one Writer agent per section and runs them at the same time
    check_numbers()           adds up November in Python and lists every dollar amount the document shows

The building blocks:
    an agent inside a tool    draft_sections is an async tool that calls Runner.run for each writer
    asyncio.gather            the writers' runs overlap, so four sections take about as long as one
    a scoped tool             each writer can write only its own section, so writers cannot overwrite each other
    shared hooks              every writer reports to the studio server's hooks, so the page names who did what
    a check in code           the model writes the prose; Python does the arithmetic it is checked against

The page and server are stop 2's, reused as they are.
"""

import asyncio
import os
import re
import sys
from collections import defaultdict
from decimal import Decimal

from agents import Agent, Runner, function_tool

from agent_workshop import bank
from agent_workshop.chapters import load
from agent_workshop.model import model

# Stop 2's files, loaded once each. Both use the same `document` module, so the writers, the Editor
# and the page all see one document.
studio = load("2", "agent.py")
server = load("2", "backend/server.py")
document = studio.document

FIRST = "Write my November spending report with your writers, then check the numbers"
PLACEHOLDER = "*Writing…*"
MONTH = ("2026-11-01", "2026-11-30")


# ---- the writers -----------------------------------------------------------------------------------


def writer_for(heading: str, outline: list[str], brief: str) -> Agent:
    """One Writer agent per section. It can read the bank data and the document, and write one section."""

    def write_my_section(markdown: str) -> str:
        """Write the body of your section in Markdown (tables allowed). Calling it again replaces it."""
        return document.write_section(heading, markdown)

    # The tool is built inside this function, so `heading` is fixed for this writer: whatever the model
    # asks, it can only change its own section.
    write = function_tool(write_my_section, name_override="write_section")
    return Agent(
        name=f"Writer: {heading}",
        instructions=(
            f"You write one section, '{heading}', of a {bank.BANK} customer's spending report for "
            f"November 2026 ({MONTH[0]} to {MONTH[1]}). The full outline is: {', '.join(outline)}; other "
            "writers handle the other sections at the same time, so cover only yours. "
            f"Brief from the editor: {brief or 'none'}. Get the figures with get_transactions, then call "
            "write_section once, without repeating the heading (the page shows it). Spending means card and account payments: leave out income and transfers "
            "to savings unless your section is about them. Keep it short: a few sentences or one table."
        ),
        tools=[function_tool(bank.get_transactions), function_tool(document.read_document), write],
        model=model(),
    )


async def draft_sections(headings: list[str], brief: str = "") -> str:
    """Add these sections to the document in this order, then have one writer draft each of them at the
    same time. `brief` is what every writer should know (the reader's request, the tone). Returns which
    sections were written."""
    for heading in headings:
        document.write_section(heading, PLACEHOLDER)  # the page shows the outline before any writer starts
    writers = [writer_for(h, headings, brief) for h in headings]
    # gather starts every run before waiting on any of them; the model calls are the slow part, so they
    # overlap. The same hooks object puts each writer's steps on the page under its own name.
    # return_exceptions keeps one writer's failure (a turn limit, a model error) from cancelling the
    # others; the failure comes back as a value and is reported to the Editor below.
    results = await asyncio.gather(*(
        Runner.run(w, f"Write the '{heading}' section.", hooks=server.hooks,
                   max_turns=10, run_config=server.IN_ORDER)
        for heading, w in zip(headings, writers)
    ), return_exceptions=True)
    failed = [f"{h} ({type(r).__name__}: {r})" for h, r in zip(headings, results) if isinstance(r, BaseException)]
    unwritten = [s.heading for s in document.sections if s.markdown == PLACEHOLDER]
    report = f"wrote {len(headings) - len(unwritten)} sections"
    if failed:
        report += f"; these writers failed: {'; '.join(failed)}"
    if unwritten:
        report += f"; still empty: {', '.join(unwritten)}"
    return report


# ---- the checker -----------------------------------------------------------------------------------
# The model is good at prose and unreliable at adding up: it can be a dollar off, or count the $600
# transfer to savings as spending. So the totals come from Python, and the model's job is only to fix
# the text where the two disagree.

CATEGORY_WORDS = {
    "groceries": r"grocer", "dining": r"dining|restaurant", "travel": r"travel", "transport": r"transport",
    "shopping": r"shopping", "subscriptions": r"subscription", "bills": r"bill|utilit", "fees": r"\bfees?\b",
    "income": r"income|salary|payroll", "transfer": r"transfer|saving",
}
TOTAL_WORDS = re.compile(r"total|spent|spending|overall")
# An amount written right after "totaling" or "a total of" claims to be a total, so it is always checked,
# even on a line that also states another total correctly. "spent $95 on" is left out: it often names one charge.
CLAIMED_TOTAL = re.compile(r"(?:totall?ing|total of|totals?)\s+(?:of\s+)?\$\s?(\d[\d,]*(?:\.\d{1,2})?)")
# "$1,234.56", or a bare "1234.56" as in a table cell; never a percentage.
AMOUNT = re.compile(r"\$\s?(\d[\d,]*(?:\.\d{1,2})?)|\b(\d[\d,]*\.\d{2})\b(?!\s?%)")


def _november() -> list[dict]:
    return [t for t in bank._load("transactions.json")
            if t["customer"] == bank.CURRENT_CUSTOMER and MONTH[0] <= t["date"] <= MONTH[1]]


def _totals() -> dict[str, Decimal]:
    # Decimal, because adding floats can end in .7299999 and then no amount would match exactly.
    totals: dict[str, Decimal] = defaultdict(Decimal)
    for t in _november():
        totals[t["category"]] += abs(Decimal(str(t["amount"])))
    totals["spending"] = sum(v for k, v in totals.items() if k not in ("income", "transfer"))
    return dict(totals)


def _money(value: Decimal) -> str:
    return f"${value:,.2f}"


def check_numbers() -> str:
    """Compare every dollar amount in the document with November's totals computed in code from the
    bank's records. Returns the correct totals and each line whose number disagrees, with the right
    figure. Call this after the sections are written, then fix each mismatch with replace_text."""
    totals = _totals()
    rows = _november()
    single = {abs(Decimal(str(t["amount"]))) for t in rows}  # an amount for one transaction is fine as is
    by_merchant: dict[str, Decimal] = defaultdict(Decimal)
    for t in rows:
        by_merchant[t["merchant"]] += abs(Decimal(str(t["amount"])))
    allowed = single | set(by_merchant.values())  # so are subtotals like "two hotel charges, $902.40"
    allowed |= set(totals.values())  # and any real total, such as a "Total" row under the Travel table
    # Foreign amounts from the notes ("EUR 412.80") are what the receipt said, so they are fine too.
    allowed |= {Decimal(n) for t in rows for n in re.findall(r"\d+\.\d{2}", t.get("note", ""))}

    found, mismatches, unverified = 0, [], []
    for section in document.sections:
        for line in section.markdown.splitlines():
            amounts = [Decimal((a or b).replace(",", "")) for a, b in AMOUNT.findall(line)]
            found += len(amounts)
            # Which totals could this line be stating? The categories it names, and overall spending if
            # it says "total" or "spent". A line that names none (a date and a merchant) is not checked.
            lowered = line.lower()
            expected = {c: totals.get(c, Decimal(0)) for c, words in CATEGORY_WORDS.items() if re.search(words, lowered)}
            if len(expected) > 1:  # "subscriptions and bills: $128.74" states the two combined
                expected[" and ".join(expected)] = sum(expected.values())
            if TOTAL_WORDS.search(lowered):
                expected["total spending"] = totals["spending"]
            # A line that already states one of its totals correctly is right; its other numbers are
            # details such as an average or the sum of two charges.
            states_a_total = any(a in expected.values() for a in amounts)
            claimed = {Decimal(a.replace(",", "")) for a in CLAIMED_TOTAL.findall(lowered)}
            for amount in dict.fromkeys(amounts):  # once per amount; the message says how many times
                times = amounts.count(amount)
                if not expected or amount in expected.values() or amount in allowed:
                    continue
                what, right = min(expected.items(), key=lambda kv: abs(kv[1] - amount))  # the nearest one
                hint = ""
                if amount in claimed and "total spending" in expected and len(expected) > 2:
                    # "spending across travel, dining and shopping totaling $X" claims the month's total;
                    # the nearest combined sum of the named categories would be a wrong correction.
                    what, right = "total spending", totals["spending"]
                if amount == totals["spending"] + totals.get("transfer", 0):
                    what, right = "total spending", totals["spending"]
                    hint = " (the document counts the transfer to savings as spending)"
                # Only a number near a total is likely to be that total stated wrongly. Anything else
                # (an average, a sum of two categories) cannot be checked against one figure.
                elif amount not in claimed and (states_a_total or abs(amount - right) > right * Decimal("0.15")):
                    unverified.append(f"- {section.heading}: {_money(amount)} in {line.strip()!r}")
                    continue
                count = f" ({times} times; fix each)" if times > 1 else ""
                mismatches.append(f"- {section.heading}: says {_money(amount)}{count} in {line.strip()!r}; "
                                  f"{what} is {_money(right)}{hint}")

    lines = [f"Totals computed in code from {len(rows)} November transactions "
             "(spending leaves out income and the transfer to savings):"]
    lines += [f"  {k}: {_money(v)}" for k, v in sorted(totals.items()) if k != "spending"]
    lines.append(f"  total spending: {_money(totals['spending'])}")
    lines.append(f"Dollar amounts found in the document: {found}.")
    lines += ["Mismatches:", *mismatches] if mismatches else ["No mismatches: every total in the document matches."]
    if unverified:
        lines += ["Unverified (not a category or overall total, so not checked; leave these as they are):",
                  *unverified]
    return "\n".join(lines)


# ---- the editor ------------------------------------------------------------------------------------

agent = studio.agent.clone(
    name="Editor",
    instructions=studio.agent.instructions
    + " You lead a team of writers. To build a report: set_title, then call draft_sections once with every "
    "heading in order (start with a short Summary) and a one-line brief. When the writers finish, call "
    "check_numbers and fix each mismatch it lists with replace_text, using the figure it gives. "
    "Do not do the arithmetic yourself.",
    tools=[*studio.agent.tools, function_tool(draft_sections), function_tool(check_numbers)],
)
# What `workshop explain 5.2` compares against: the Studio agent in stop 2's agent.py.
BASE = studio.agent


if __name__ == "__main__":
    if sys.stdin.isatty() or os.environ.get("WORKSHOP_SERVE"):
        server.serve(agent)
    else:
        server.run_once(agent, FIRST)
        server.print_events()
        print("\n" + document.as_markdown())
