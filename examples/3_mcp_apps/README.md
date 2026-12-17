# 3. MCP Apps

## What if

What if the bank's tools appeared in your assistant, with their own screens?

`server.py` publishes the bank's tools once over MCP. One tool, `show_spending`, also points at a
`ui://` page. A host that supports MCP Apps (VS Code Copilot chat, Claude, or the small host in
`host/`) shows that page as a spending card beside the chat. The card's Dispute button calls the
server's `open_dispute` tool through the host, with no model in between. A client without MCP Apps,
such as the agent in `main.py`, calls the same tool and reads the same data as text.

## Run it

All commands run from the repo root.

**The agent** (needs `OPENAI_API_KEY` or the Azure variables, see the top-level README):

```
uv run workshop run 3
```

It lists the server's tools, shows that `show_spending` carries `_meta.ui.resourceUri`, then answers
"How did my November spending break down?" by calling `show_spending` over MCP.

**The local host** (no model and no API key):

```
uv run python examples/3_mcp_apps/host/server.py
```

Open <http://localhost:8767>. The card renders in a sandboxed frame; the right-hand panel lists each
message between the host and the card. Press Dispute on the second Casa Alfama Hotel charge (marked
"possible duplicate"): the card shows the dispute reference, and the panel shows the `tools/call`
and its result. Add `?month=2026-10` to the URL for another month. The page loads the MCP Apps
library from cdn.jsdelivr.net, so the browser needs internet access.

Disputes are saved in `.state/bank.json`. Start a demo clean with
`uv run python -c "from agent_workshop import bank; bank.reset_state()"`.

**VS Code Copilot chat.** Add one of these to `.vscode/mcp.json` in the repo, then start the server
from the MCP view and ask Copilot (agent mode) "How did my November spending break down?".

Started by VS Code over stdio:

```json
{
  "servers": {
    "harbor-bank": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "--directory", "${workspaceFolder}", "python", "examples/3_mcp_apps/server.py"]
    }
  }
}
```

Or running on its own over HTTP (`uv run python examples/3_mcp_apps/server.py --http` first):

```json
{
  "servers": {
    "harbor-bank": { "type": "http", "url": "http://127.0.0.1:8766/mcp" }
  }
}
```

Status: the server's tool metadata and resource were checked with a Python MCP client over stdio and
HTTP. Rendering inside VS Code has not been tried; it needs a VS Code build with MCP Apps support.

## How it's built

| Piece | Where |
|---|---|
| The `Apps` extension that stamps tools and serves `ui://` pages | `server.py:79` |
| `show_spending`, bound to the card with `resource_uri` | `server.py:82` |
| The card's HTML, served as `text/html;profile=mcp-app`, with its CSP | `server.py:107`, `server.py:111` |
| The plain bank tools on the same server | `server.py:118` to `server.py:123` |
| stdio by default, streamable HTTP with `--http` | `server.py:129` |
| The card: create the App, set handlers, then connect | `web/spending.html:90`, `:104`, `:122` |
| The Dispute button calling a server tool through the host | `web/spending.html:135` |
| Host backend: advertise MCP Apps support to the server | `host/server.py:48` |
| Host backend: find the tool's `resourceUri`, call it, read the page | `host/server.py:66`, `:77` |
| Host backend: refuse tools the screen may not call | `host/server.py:101` |
| Host page: sandboxed frame and the CSP built from the server's list | `host/index.html:76`, `:83` |
| Host page: the AppBridge, relaying `tools/call` and sending the result | `host/index.html:99`, `:108`, `:123` |
| The agent: 1.5's agent with its tools swapped for the MCP server | `agent.py:20`, `agent.py:37` |
| Discovery printout and the run | `main.py:24` |

The card never talks to the server. It receives the tool result from the host, and every tool call
it makes goes through the host, which holds the MCP session and decides what to forward.
