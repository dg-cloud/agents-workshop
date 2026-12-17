"""The fictional bank every chapter runs on: one signed-in customer, their accounts and card
transactions, and the bank's policy documents. All names, numbers and people are made up.

The bank's name comes from WORKSHOP_BANK (default "Harbor Bank"), so the deck can match the room.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

BANK = os.environ.get("WORKSHOP_BANK", "Harbor Bank")
TODAY = "2026-12-16"
FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "bank"

# The signed-in customer comes from the session, never from the model. Tools read it here, so a
# prompt cannot ask for another customer's data by passing a different id.
CURRENT_CUSTOMER = "C-1001"


def _load(name: str) -> list[dict]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _named(text: str) -> str:
    return text.replace("{bank}", BANK)


def get_accounts() -> str:
    """List the signed-in customer's accounts and cards with their current balances."""
    rows = [a for a in _load("accounts.json") if a["customer"] == CURRENT_CUSTOMER]
    return json.dumps([{k: v for k, v in a.items() if k != "customer"} for a in rows])


def get_transactions(since: str, until: str = "", category: str = "") -> str:
    """List the signed-in customer's card and account transactions between two dates (YYYY-MM-DD,
    inclusive). Optionally filter by category: groceries, dining, travel, transport, shopping,
    subscriptions, bills, fees, income, transfer."""
    until = until or TODAY
    rows = [
        t for t in _load("transactions.json")
        if t["customer"] == CURRENT_CUSTOMER
        and since <= t["date"] <= until
        and (not category or t["category"] == category.lower())
    ]
    lines = [
        f"{t['id']}  {t['date']}  {t['merchant']:<28} {t['amount']:>9.2f} {t['currency']}  {t['category']}"
        + (f"  ({t['note']})" if t.get("note") else "")
        for t in rows
    ]
    return "\n".join(lines) or "no transactions"


# ---- actions that change something ------------------------------------------------------------------
# Kept in one JSON file under .state/ (git-ignored), so every example and the MCP server see the same
# disputes and card freezes, whichever folder they run from.

STATE = FIXTURES.parents[1] / ".state" / "bank.json"


def _state() -> dict:
    return json.loads(STATE.read_text()) if STATE.exists() else {"disputes": [], "frozen_cards": []}


def _save(state: dict) -> None:
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2))


def reset_state() -> None:
    """Forget every dispute and freeze, so a demo starts clean."""
    STATE.unlink(missing_ok=True)


def open_dispute(transaction_id: str, reason: str) -> str:
    """Open a card dispute for one of the customer's transactions. Returns the dispute reference."""
    known = {t["id"] for t in _load("transactions.json") if t["customer"] == CURRENT_CUSTOMER}
    if transaction_id not in known:
        return f"no transaction {transaction_id} on this customer's account"
    state = _state()
    if any(d["transaction"] == transaction_id for d in state["disputes"]):
        return f"{transaction_id} is already disputed"
    ref = f"D-{7001 + len(state['disputes'])}"
    state["disputes"].append({"ref": ref, "transaction": transaction_id, "reason": reason, "opened": TODAY})
    _save(state)
    return f"dispute {ref} opened for {transaction_id}"


def list_disputes() -> str:
    """List the customer's open card disputes."""
    return json.dumps(_state()["disputes"]) if _state()["disputes"] else "no open disputes"


def freeze_card(card_id: str, reason: str) -> str:
    """Freeze one of the customer's cards (an id starting CARD-) so no new payments go through. Returns
    a confirmation."""
    # Accounts share the id list with cards; only a card can be frozen.
    cards = {a["id"] for a in _load("accounts.json")
             if a["customer"] == CURRENT_CUSTOMER and a["id"].startswith("CARD-")}
    if card_id not in cards:
        return f"no card {card_id} on this customer's account"
    state = _state()
    state["frozen_cards"].append({"card": card_id, "reason": reason, "on": TODAY})
    _save(state)
    return f"card {card_id} frozen"


def _policies() -> list[dict]:
    docs = []
    for path in sorted((FIXTURES / "policies").glob("*.md")):
        head, body = _named(path.read_text(encoding="utf-8")).split("\n---\n", 1)
        meta = dict(line.split(": ", 1) for line in head.strip("-\n").splitlines())
        docs.append({**meta, "body": body.strip()})
    return docs


def search_policies(query: str) -> str:
    """Search the bank's policy documents, card terms and fee schedules. Returns the best passages
    with their title, source and effective date."""
    words = set(re.findall(r"[a-z0-9$%]+", query.lower())) - {"the", "a", "an", "to", "of", "my", "i", "can", "is"}
    scored = []
    for doc in _policies():
        text = f"{doc['title']} {doc['body']}".lower()
        score = sum(text.count(w) for w in words)
        if score:
            scored.append((score, doc))
    top = [d for _, d in sorted(scored, key=lambda s: -s[0])[:4]]
    return "\n\n".join(f"[{d['title']} | {d['source']} | {d['date']}]\n{d['body']}" for d in top) or "no matches"
