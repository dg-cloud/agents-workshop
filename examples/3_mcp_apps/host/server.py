"""A tiny MCP Apps host: the part of VS Code or Claude that puts a server's screen on the page.

    uv run python examples/3_mcp_apps/host/server.py     # then open http://localhost:8767

A host has two halves. This file is the half with the MCP session: it starts ../server.py as a child
process, lists its tools, calls the one with a screen, and reads the screen's HTML. index.html is the
half in the browser: it puts that HTML in a sandboxed iframe and relays messages between the frame and
this backend. No model runs here; the page plays the moment after a model chose to call show_spending.
"""

from __future__ import annotations

import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from mcp import Client, StdioServerParameters
from mcp.client.extension import advertise
from mcp.server.apps import APP_MIME_TYPE, EXTENSION_ID
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Route

from agent_workshop import bank

HERE = Path(__file__).resolve().parent
MCP_SERVER = HERE.parent / "server.py"
PORT = 8767


def _json(model) -> dict:
    # MCP results are pydantic models. by_alias gives the wire names (structuredContent, _meta), which is
    # what the browser-side AppBridge expects to forward to the frame.
    return model.model_dump(mode="json", by_alias=True, exclude_none=True)


@asynccontextmanager
async def lifespan(app: Starlette):
    # One MCP session for the life of the host, opened inside uvicorn's event loop. Every request reuses
    # it, the way an editor keeps one connection per configured server.
    #
    # `advertise` puts the Apps extension in the client's capabilities, telling the server this client
    # can render text/html;profile=mcp-app. A server may check it with mcp.server.apps.client_supports_apps
    # to shape its answer; server.py returns the same data either way, so a chat-only client loses nothing.
    # The child gets a minimal environment unless told otherwise; passing this process's environment lets
    # WORKSHOP_BANK through.
    params = StdioServerParameters(command=sys.executable, args=[str(MCP_SERVER)], env=dict(os.environ))
    # Disputes opened from an earlier run would show as "already disputed" on the card's buttons.
    bank.reset_state()
    apps = advertise(EXTENSION_ID, {"mimeTypes": [APP_MIME_TYPE]})
    async with Client(params, extensions=[apps]) as client:
        app.state.mcp = client
        yield


async def tools_by_name(client: Client) -> dict:
    return {tool.name: tool for tool in (await client.list_tools()).tools}


async def open_screen(request: Request) -> JSONResponse:
    """What a host does after the model calls a tool that has a screen."""
    client: Client = request.app.state.mcp
    month = request.query_params.get("month", "2026-11")
    tools = await tools_by_name(client)

    # 1. The tool's _meta.ui.resourceUri says which ui:// resource draws its result.
    tool = tools["show_spending"]
    uri = (tool.meta or {}).get("ui", {}).get("resourceUri")
    if not uri:
        return JSONResponse({"error": "show_spending has no ui resource"}, status_code=500)

    # 2. Call the tool. In a real host the model picked these arguments; here the page passes them.
    arguments = {"month": month}
    result = await client.call_tool("show_spending", arguments)

    # 3. Read the screen. A host refuses any other MIME type, because only this profile promises a
    #    page written for the sandbox and the postMessage protocol.
    content = (await client.read_resource(uri)).contents[0]
    if content.mime_type != APP_MIME_TYPE:
        return JSONResponse({"error": f"{uri} is {content.mime_type}, not {APP_MIME_TYPE}"}, status_code=500)

    return JSONResponse({
        "tool": tool.name,
        "resourceUri": uri,
        "arguments": arguments,
        "result": _json(result),
        "html": content.text,
        # The server's declared origins. index.html turns them into the frame's Content-Security-Policy.
        "csp": ((content.meta or {}).get("ui") or {}).get("csp", {}),
    })


async def call_tool(request: Request) -> JSONResponse:
    """A tools/call from the screen, which index.html relays here. The host is the gatekeeper: the
    frame has no session with the server and can only reach it through this route."""
    client: Client = request.app.state.mcp
    body = await request.json()
    name, arguments = body.get("name"), body.get("arguments") or {}

    # A tool marked visibility ["model"] is meant for the model only; a screen may not call it. A tool
    # with no visibility is open to both, which is how open_dispute is published.
    tool = (await tools_by_name(client)).get(name)
    visibility = ((tool.meta or {}).get("ui") or {}).get("visibility", ["model", "app"]) if tool else []
    if "app" not in visibility:
        return JSONResponse({"error": f"the screen may not call {name!r}"}, status_code=403)

    print(f"screen -> server  tools/call {name}({arguments})", flush=True)
    result = await client.call_tool(name, arguments)
    return JSONResponse(_json(result))


async def index(request: Request) -> FileResponse:
    return FileResponse(HERE / "index.html")


app = Starlette(
    routes=[
        Route("/", index),
        Route("/api/open", open_screen),
        Route("/api/tools/call", call_tool, methods=["POST"]),
    ],
    lifespan=lifespan,
)

if __name__ == "__main__":
    print(f"host on http://localhost:{PORT}", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
