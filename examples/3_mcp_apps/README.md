# Stop 3: MCP Apps

## What if

What if the bank's tools appeared in your assistant, with their own screens?

`server.py` publishes the bank's tools once over MCP (Model Context Protocol). One tool, `show_spending`, also
points at a `ui://` page. A host that supports MCP Apps (VS Code Copilot chat, Claude, or the small host in
`host/`) shows that page as a spending card beside the chat. The card's Dispute button calls the server's
`open_dispute` tool through the host, with no model in between. A client without MCP Apps, such as the agent
in `main.py`, calls the same tool and reads the same data as text.

## Run it

Run every command from the repo root. There are three ways in.

| Way in | Command | Needs a key | Port | Stop it |
|---|---|---|---|---|
| The agent | `uv run workshop run 3` | Yes | none (stdio) | Exits on its own |
| The local host, in a browser | `uv run python examples/3_mcp_apps/host/server.py`, then open <http://localhost:8767> | No | 8767 | Ctrl+C |
| The server alone, for another client | `uv run python examples/3_mcp_apps/server.py --http` | No | 8766 | Ctrl+C |

**The agent** starts `server.py` as a child process, lists its tools, shows that `show_spending` carries
`_meta.ui.resourceUri`, then answers "How did my November spending break down?" by calling `show_spending`
over MCP. The child process stops when the run ends.

**The local host** draws the card in a sandboxed frame; the right-hand panel lists each message between the
host and the card. Press Dispute on the second Casa Alfama Hotel charge (marked "possible duplicate"): the
card shows the dispute reference, the panel shows the `tools/call` and its result, and the terminal prints
`screen -> server  tools/call open_dispute(...)`. Add `?month=2026-10` to the URL for another month. The card
loads the MCP Apps library from cdn.jsdelivr.net, so the browser needs internet access. Disputes are saved in
`.state/bank.json`; the host clears them when it starts, so each demo starts clean.

**VS Code Copilot chat.** Add one of these to `.vscode/mcp.json` in the repo, start the server from the MCP
view, and ask Copilot (agent mode) "How did my November spending break down?".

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

Status: the server's tool metadata and resource were checked with a Python MCP client over stdio and HTTP.
Rendering inside VS Code Copilot chat and inside Claude has not been tried; it needs a client build with MCP
Apps support.

## What you'll see

`uv run workshop run 3` on gpt-4.1, 2026-12-16 (6 seconds):

```text
 discover  show_spending  _meta.ui.resourceUri = ui://bank/spending.html
 discover  get_accounts
 discover  get_transactions
 discover  open_dispute
     goal  How did my November spending break down?
   step 1  show_spending({"month":"2026-11"})
  observe  {
  "month": "2026-11",
  "currency": "USD",
  "total": 2493.73,
...
   answer  Your total spending for November was $2,493.73. Here’s a breakdown by category:

- Travel: $997.40 (mainly hotel stays and a seat upgrade)
- Shopping: $741.99 (including a significant Black Friday purchase)
```

Only `show_spending` carries a screen; the other three are plain tools on the same server. gpt-4.1-mini made
the same call and gave the same totals. The local host was not part of the recorded runs.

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
| Host backend: advertise MCP Apps support to the server | `host/server.py:53` |
| Host backend: clear old disputes at start | `host/server.py:52` |
| Host backend: find the tool's `resourceUri`, call it, read the page | `host/server.py:71`, `:81` |
| Host backend: refuse tools the screen may not call | `host/server.py:106` |
| Host page: sandboxed frame and the CSP built from the server's list | `host/index.html:85`, `:93` |
| Host page: the AppBridge, relaying `tools/call` and sending the result | `host/index.html:109`, `:118`, `:133` |
| The agent: 1.6's agent with its tools swapped for the MCP server | `agent.py:30`, `agent.py:34` |
| Discovery printout and the run | `main.py:24` |

The card never talks to the server. It receives the tool result from the host, and every tool call it makes
goes through the host, which holds the MCP session and decides what to forward.

## Try this

| Change | What should happen |
|---|---|
| Open <http://localhost:8767/?month=2026-10> on the local host | The card shows October's spending, with no duplicate hotel charge |
| Add a function to `server.py` with `server.tool()` (for example `server.tool()(bank.search_policies)`) and run `uv run workshop run 3` | It appears in the `discover` lines, and the agent can call it without any change to `agent.py` |
| Change `visibility=["model", "app"]` to `["model"]` at `server.py:82` | The agent still calls `show_spending`; a card that called it would get a 403 from the host (`host/server.py:107`) |

## Read next

| Link | Why read it |
|---|---|
| [MCP specification, 2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25) | Hosts, clients and servers, and the security principles every host is expected to follow |
| [MCP tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) | `tools/list`, `tools/call` and `structuredContent`, which `show_spending` returns |
| [MCP Apps repository](https://github.com/modelcontextprotocol/ext-apps) | The SDK the card and the host page load, with examples |
| [MCP Apps specification (SEP-1865)](https://github.com/modelcontextprotocol/ext-apps/blob/main/specification/2026-01-26/apps.mdx) | `ui://` resources, `text/html;profile=mcp-app`, the sandbox and the messages between frame and host |
| [OpenAI Agents SDK: MCP](https://openai.github.io/openai-agents-python/mcp/) | `MCPServerStdio` and the other transports `agent.py` can use |
