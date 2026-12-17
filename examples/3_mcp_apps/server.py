"""The bank's tools published once as an MCP server, with one tool that carries its own screen.

    uv run python examples/3_mcp_apps/server.py          # stdio: a client starts this file as a child process
    uv run python examples/3_mcp_apps/server.py --http   # streamable HTTP on http://127.0.0.1:8766/mcp

Any MCP client can call these tools: the agent in main.py, VS Code Copilot, Claude. A client that also
speaks the MCP Apps extension sees that `show_spending` points at a `ui://` resource, reads that HTML,
and renders it in a sandboxed frame beside the chat. The screen then calls the server's tools through
the host, so the Dispute button reaches `open_dispute` without the model in the loop.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from mcp.server.apps import Apps, ResourceCsp
from mcp.server.mcpserver import MCPServer
from pydantic import BaseModel

from agent_workshop import bank

SPENDING_UI = "ui://bank/spending.html"
HTML = Path(__file__).resolve().parent / "web" / "spending.html"
HTTP_PORT = 8766

# Income and transfers between the customer's own accounts move money without spending it.
NOT_SPENDING = {"income", "transfer"}


# ---- the data the screen draws ---------------------------------------------------------------------
# Returning a pydantic model makes the server publish an output schema and send the result twice:
# as `structuredContent` (JSON the screen reads) and as text (what a model reads). One return value
# serves a chat-only client and an Apps host alike, which is the graceful fallback the extension asks for.


class Transaction(BaseModel):
    id: str
    date: str
    merchant: str
    amount: float
    category: str
    note: str = ""


class Category(BaseModel):
    category: str
    total: float
    count: int


class SpendingSummary(BaseModel):
    month: str
    currency: str
    total: float
    categories: list[Category]
    transactions: list[Transaction]


def _month_rows(month: str) -> list[dict]:
    # The fixture file is the bank's ledger. Filtering on CURRENT_CUSTOMER here, never on an argument,
    # keeps the rule from bank.py: the model cannot ask for another customer's month.
    rows = json.loads((bank.FIXTURES / "transactions.json").read_text(encoding="utf-8"))
    return [
        r for r in rows
        if r["customer"] == bank.CURRENT_CUSTOMER
        and r["date"].startswith(month)
        and r["category"] not in NOT_SPENDING
        and r["amount"] < 0
    ]


# ---- the MCP Apps extension ------------------------------------------------------------------------
# `Apps` adds two things to an ordinary server: tools stamped with `_meta.ui.resourceUri`, and `ui://`
# resources served as `text/html;profile=mcp-app`. A client that never asked for the extension still
# sees `show_spending` as a normal tool and ignores the metadata.

apps = Apps()


@apps.tool(resource_uri=SPENDING_UI, visibility=["model", "app"])
def show_spending(month: str = "2026-11") -> SpendingSummary:
    """Summarise the signed-in customer's card spending for one month (YYYY-MM): the total, a
    total per category, and every transaction. Hosts that support MCP Apps show it as a card."""
    rows = _month_rows(month)
    totals: dict[str, Category] = {}
    for r in rows:
        cat = totals.setdefault(r["category"], Category(category=r["category"], total=0, count=0))
        cat.total = round(cat.total - r["amount"], 2)
        cat.count += 1
    return SpendingSummary(
        month=month,
        currency="USD",
        total=round(-sum(r["amount"] for r in rows), 2),
        categories=sorted(totals.values(), key=lambda c: -c.total),
        transactions=[
            Transaction(id=r["id"], date=r["date"], merchant=r["merchant"], amount=-r["amount"],
                        category=r["category"], note=r.get("note", ""))
            for r in rows
        ],
    )


# The HTML is read once at start-up. The CSP lists every origin the screen loads code from; a host
# builds the frame's Content-Security-Policy from it, so a script from any other origin is blocked.
apps.add_html_resource(
    SPENDING_UI,
    HTML.read_text(encoding="utf-8"),
    title="Spending card",
    csp=ResourceCsp(resource_domains=["https://cdn.jsdelivr.net"]),
    prefers_border=True,
)


# ---- the server ------------------------------------------------------------------------------------

server = MCPServer(f"{bank.BANK} tools", instructions=f"Tools for the signed-in {bank.BANK} customer.", extensions=[apps])
# The same plain functions the earlier examples gave the agent directly. MCP reads their names, type
# hints and docstrings to write each tool's schema, the way function_tool did in 1.5.
server.tool()(bank.get_accounts)
server.tool()(bank.get_transactions)
server.tool()(bank.open_dispute)


if __name__ == "__main__":
    if "--http" in sys.argv:
        # Streamable HTTP for clients that connect by URL, such as VS Code's mcp.json "url" entry.
        server.run("streamable-http", port=HTTP_PORT)
    else:
        server.run()  # stdio: the client owns the process and talks over stdin/stdout
