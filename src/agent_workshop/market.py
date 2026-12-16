"""The private, synthetic market data the research agent works on. Every company here is fictional."""

from __future__ import annotations

import json
import re
from pathlib import Path

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def products() -> list[dict]:
    return json.loads((FIXTURES / "products.json").read_text(encoding="utf-8"))


def list_changes(since: str) -> str:
    """List product changes in the AI coding assistant market on or after a date (YYYY-MM-DD)."""
    rows = [
        f"{c['date']}  {p['name']} ({p['vendor']}): {c['change']}"
        for p in products()
        for c in p["changes"]
        if c["date"] >= since
    ]
    return "\n".join(sorted(rows, reverse=True)) or "no changes"


def lookup_product(name: str) -> str:
    """Get the current plan, price and features for one product by name."""
    for p in products():
        if p["name"].lower() == name.lower():
            return json.dumps({k: p[k] for k in ("name", "vendor", "plans", "features")})
    return f"unknown product {name!r}; known: {', '.join(p['name'] for p in products())}"


def _docs() -> list[dict]:
    docs = []
    for path in sorted((FIXTURES / "corpus").glob("*.md")):
        head, body = path.read_text(encoding="utf-8").split("\n---\n", 1)
        meta = dict(line.split(": ", 1) for line in head.strip("-\n").splitlines())
        docs.append({**meta, "file": path.name, "body": body.strip()})
    return docs


def search_docs(query: str) -> str:
    """Search the research corpus. Returns the best passages with their title, source and date."""
    words = set(re.findall(r"[a-z0-9$]+", query.lower()))
    scored = []
    for doc in _docs():
        text = f"{doc['title']} {doc['body']}".lower()
        score = sum(text.count(w) for w in words)
        if score:
            scored.append((score, doc))
    top = [d for _, d in sorted(scored, key=lambda s: -s[0])[:4]]
    return "\n\n".join(f"[{d['title']} | {d['source']} | {d['date']}]\n{d['body']}" for d in top) or "no matches"
