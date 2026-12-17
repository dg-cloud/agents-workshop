"""What if it answered from the bank's documents and said which one it trusted?

A search that returns every file sharing a word mixes the current card terms, the old ones, and a
forum post. This example chunks each document, keeps the current passages, and still shows the ones
it outranked. After the answer, code checks that the cited rule was actually retrieved.
"""

import json
import re
from dataclasses import dataclass

from agent_workshop import bank
from agent_workshop.model import MODEL, client

QUESTION = (
    "The Lisbon hotel charged me twice in November. Can I still dispute the extra charge, and by when? "
    "Name the document you used."
)
STOP = {"the", "a", "an", "to", "of", "my", "i", "can", "is", "and", "or", "for", "in", "on", "by", "it",
        "me", "that", "this", "with", "from", "be", "still", "how", "does", "did", "was", "were", "what"}


@dataclass
class Passage:
    title: str
    source: str
    date: str
    status: str  # current, superseded, or unverified
    text: str


def _stem(word: str) -> str:
    # "charge" matches "charges"; whole words only would miss the plural.
    return word[:5] if len(word) > 5 else word


def _words(text: str) -> set[str]:
    # The bank's name is in every document, so it cannot be what makes two passages about the same thing.
    skip = {_stem(w) for w in STOP | set(bank.BANK.lower().split())}
    return {_stem(w) for w in re.findall(r"[a-z]+", text.lower())} - skip


def _status(source: str) -> str:
    lowered = source.lower()
    if "unverified" in lowered:
        return "unverified"
    if "superseded" in lowered:
        return "superseded"
    return "current"


def library() -> list[Passage]:
    """One passage per paragraph, with the document's date and whether it is still in force."""
    passages = []
    for path in sorted((bank.FIXTURES / "policies").glob("*.md")):
        raw = path.read_text(encoding="utf-8").replace("{bank}", bank.BANK)
        head, body = raw.split("\n---\n", 1)
        meta = dict(line.split(": ", 1) for line in head.strip("-\n").splitlines())
        for paragraph in body.strip().split("\n\n"):
            if paragraph.strip():
                passages.append(Passage(meta["title"], meta["source"], meta["date"], _status(meta["source"]),
                                         paragraph.strip()))
    return passages


def shelf() -> str:
    lines, seen = [], set()
    for passage in library():
        if passage.title in seen:
            continue
        seen.add(passage.title)
        lines.append(f"  [{passage.status}] {passage.title}  {passage.date}")
    return "\n".join(lines)


# The passages the last search told the model to follow. The check at the end reads this.
FOLLOWED: list[Passage] = []


def _shared(query: str, passage: Passage) -> set[str]:
    return _words(query) & _words(f"{passage.title} {passage.text}")


def _show(passage: Passage) -> str:
    return f"[{passage.status}] {passage.title} | {passage.source} | {passage.date}\n{passage.text}"


def search_knowledge(query: str) -> str:
    """Search the bank's documents. Returns the current passages that match, then any older or
    unverified passage that matched the same words, marked so it is not followed."""
    scored = [(len(_shared(query, p)), p) for p in library()]
    scored = [(n, p) for n, p in scored if n]
    if not scored:
        return "no matching passages"
    best = max(n for n, _ in scored)
    # A current passage has to share almost as many words as the best hit. One shared word is not enough.
    chosen = [p for n, p in scored if p.status == "current" and n >= max(2, best)]
    chosen = sorted(chosen, key=lambda p: p.date, reverse=True)[:2]
    if not chosen:
        chosen = [max(scored, key=lambda item: item[0])[1]]
    # A conflict has to share two words with the passage we kept. One shared word, such as
    # "transaction", would also pull in the fee schedule.
    kept = set().union(*(_words(f"{p.title} {p.text}") for p in chosen))
    conflicts = [p for _, p in scored if p.status != "current" and p not in chosen and _shared(query, p)
                 and len(_words(f"{p.title} {p.text}") & kept) >= 2]

    FOLLOWED.clear()
    FOLLOWED.extend(chosen)
    lines = ["Follow these passages. Cite each claim as [title, date].", *(_show(p) for p in chosen)]
    if conflicts:
        lines.append("These also matched, and they disagree. Do not follow them:")
        lines.extend(_show(p) for p in conflicts)
    return "\n\n".join(lines)


def check_answer(answer: str) -> str:
    """The cited rule has to be one of the passages the search returned, and the day-count has to be
    in that passage. A fluent answer that quotes the forum post fails here."""
    if not FOLLOWED:
        return "check skipped: search_knowledge was not called"
    for passage in FOLLOWED:
        rule = re.search(r"\d+ days", passage.text)
        if passage.date in answer and (rule is None or rule.group(0) in answer):
            quoted = f', and "{rule.group(0)}" is in that passage' if rule else ""
            return f"check passed: {passage.title} ({passage.date}) was retrieved{quoted}"
    titles = ", ".join(f"{p.title} ({p.date})" for p in FOLLOWED)
    return f"check failed: the answer does not cite a retrieved passage ({titles})"


GET_TRANSACTIONS = {
    "type": "function",
    "function": {
        "name": "get_transactions",
        "description": "List the customer's transactions between two dates, optionally for one category "
        "(groceries, dining, travel, transport, shopping, subscriptions, bills, fees, income, transfer).",
        "parameters": {
            "type": "object",
            "properties": {
                "since": {"type": "string", "description": "Start date, YYYY-MM-DD"},
                "until": {"type": "string", "description": "End date, YYYY-MM-DD"},
                "category": {"type": "string"},
            },
            "required": ["since"],
        },
    },
}
SEARCH = {
    "type": "function",
    "function": {
        "name": "search_knowledge",
        "description": "Search the bank's policies, card terms and fee schedules. Returns the current "
        "passages and names any older or unverified passage that disagrees.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "What to look for"}},
            "required": ["query"],
        },
    },
}
TOOLS = [GET_TRANSACTIONS, SEARCH]
FUNCTIONS = {"get_transactions": bank.get_transactions, "search_knowledge": search_knowledge}

SYSTEM = (
    f"You are the {bank.BANK} assistant. Today is {bank.TODAY}. Answer from the customer's transactions "
    "and from search_knowledge. Cite each rule as [title, date]. When the tool shows a passage not to "
    "follow, say what it claims and that you did not use it."
)


def agent_turn(messages: list, max_steps: int = 6) -> str:
    llm = client()
    for step in range(1, max_steps + 1):
        message = llm.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS).choices[0].message
        messages.append(message)
        if not message.tool_calls:
            return message.content
        for call in message.tool_calls:
            args = json.loads(call.function.arguments)
            print(f"STEP {step}: model calls {call.function.name}({args})")
            output = FUNCTIONS[call.function.name](**args)
            print(f"        tool returns:\n{output}\n")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": output})
    return "Stopped: hit the step limit."


if __name__ == "__main__":
    print(f"library: {len(library())} passages\n{shelf()}\n")
    print(f"YOU:    {QUESTION}")
    answer = agent_turn([
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": QUESTION},
    ])
    print(f"AGENT:  {answer}\n")
    print(f"CHECK:  {check_answer(answer)}")
