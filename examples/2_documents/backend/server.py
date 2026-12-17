"""A small studio server: it runs an agent, records each step, and serves the page that shows both.

Three things make an agent usable from a browser, and each has a place here:

    the run        ask() runs the agent with the conversation so far, so "move that section" makes sense
    the steps      Steps, a RunHooks subclass, records every tool call as a structured event
    the page       GET / serves web/index.html; GET /state returns the document, the events and busy

The page polls /state every 400ms, so a tool call shows up in the document the moment it finishes.
Any example can reuse this file: `serve(agent)` for the page, `run_once(agent, text)` for a terminal.
"""

from __future__ import annotations

import asyncio
import json
import os
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from agents import Agent, RunConfig, RunHooks, Runner, ToolExecutionConfig

import document
from agent_workshop import bank

WEB = Path(__file__).resolve().parents[1] / "web"
PAGE = WEB / "index.html"
# The Markdown renderer, served from this folder so the page works with no internet connection.
SCRIPTS = {"/marked.min.js": WEB / "marked.min.js"}
PORT = 8765
# Changes every time the server starts. 2 and 5.2 share the port, so a page left open from one run
# sees a new id after a restart and reloads, instead of drawing the old events over the new ones.
SERVER_ID = uuid.uuid4().hex
MAX_TURNS = 30  # a title, one call per section and a few edits can pass the SDK's default of 10

# The model often asks for several tool calls in one reply ("write Summary after the title, Travel after
# Summary, ..."). By default the SDK runs them all at once, so they can land in any order and an `after`
# anchor may not exist yet. One at a time keeps the document in the order the model asked for.
IN_ORDER = RunConfig(tool_execution=ToolExecutionConfig(max_function_tool_concurrency=1))

# What the page draws besides the document. Each event is a dict:
#   {kind: user | step | result | answer | error, agent: <agent name>, text, ...}
# Steps and results also carry `tool` and `call`, the tool call's id. Parallel agents interleave
# their events, so the page pairs a result with its step by `call`, never by order.
events: list[dict] = []
history: list = []
busy = threading.Event()
# Held while checking and setting `busy`, so two messages posted at once cannot both start a run.
_starting = threading.Lock()


def record(kind: str, agent: str, text: str, **extra) -> None:
    events.append({"kind": kind, "agent": agent, "text": text, **extra})


def _label(arguments: str) -> str:
    """The part of a tool call a person wants on the chip: the heading or title it touches."""
    try:
        args = json.loads(arguments or "{}")
    except json.JSONDecodeError:
        return ""
    for key in ("heading", "new_title", "headings", "category", "since"):
        if args.get(key):
            value = args[key]
            return ", ".join(value) if isinstance(value, list) else str(value)
    return ""


class Steps(RunHooks):
    """The SDK calls these methods during a run. Recording them here keeps the agent code free of logging."""

    async def on_tool_start(self, context, agent, tool):
        arguments = getattr(context, "tool_arguments", "")  # set for function tools, the JSON the model sent
        record("step", agent.name, f"{tool.name} {_label(arguments)}".strip(),
               tool=tool.name, args=arguments, call=getattr(context, "tool_call_id", ""))

    async def on_tool_end(self, context, agent, tool, result):
        record("result", agent.name, str(result)[:1500], tool=tool.name, call=getattr(context, "tool_call_id", ""))

    async def on_handoff(self, context, from_agent, to_agent):
        record("step", from_agent.name, f"hands off to {to_agent.name}", tool="handoff")


# One instance for every run. An example that starts more agents inside a tool (5.2's writers) passes
# this same object to its own Runner.run, so their steps land in the same list and on the same page.
hooks = Steps()


# ---- running the agent ---------------------------------------------------------------------------
# One event loop for the whole process. The model client binds to the loop it first ran on, so a fresh
# asyncio.run per question fails from the second question on with "Event loop is closed".

_loop: asyncio.AbstractEventLoop | None = None


def _event_loop() -> asyncio.AbstractEventLoop:
    global _loop
    if _loop is None:
        _loop = asyncio.new_event_loop()
        threading.Thread(target=_loop.run_forever, daemon=True).start()
    return _loop


def _with_selection(text: str, selection: dict | None) -> str:
    """Selected text travels as part of the message, so the model reads it like any other request."""
    if not selection or not selection.get("text"):
        return text
    return (f'The customer selected this text in the section "{selection.get("section", "")}":\n'
            f'"""{selection["text"]}"""\n\n{text}')


def ask(agent: Agent, text: str, selection: dict | None = None) -> None:
    """Run one turn of the conversation. Called from a thread, so the HTTP server keeps answering polls."""
    global history
    busy.set()
    record("user", "you", text, selection=selection)
    try:
        message = {"role": "user", "content": _with_selection(text, selection)}
        run = Runner.run(agent, history + [message], hooks=hooks, max_turns=MAX_TURNS, run_config=IN_ORDER)
        result = asyncio.run_coroutine_threadsafe(run, _event_loop()).result()
        # to_input_list() is the whole conversation including tool calls, so the next turn remembers it.
        history = result.to_input_list()
        record("answer", result.last_agent.name, str(result.final_output))
    except Exception as error:  # shown on the page instead of stopping the server mid-demo
        record("error", agent.name, f"{type(error).__name__}: {error}")
    finally:
        busy.clear()


def run_once(agent: Agent, text: str) -> None:
    """The same turn without a browser, for `workshop run` in a terminal. History carries over, so a
    second call can edit what the first one wrote."""
    ask(agent, text)


def print_events(start: int = 0) -> None:
    """Print the recorded events as a readable log, each result under the step it answers."""
    results = {e["call"]: e["text"] for e in events if e["kind"] == "result" and e.get("call")}
    for event in events[start:]:
        kind, who, text = event["kind"], event["agent"], event["text"]
        if kind == "user":
            print(f"\n{'you':>8}  {text}")
        elif kind == "step":
            print(f"{'step':>8}  {who} · {text}")
            if event.get("call") in results:
                result = results[event["call"]]
                print("          " + (result if len(result) < 1200 else result[:1200] + " ...").replace("\n", "\n          "))
        elif kind == "result":
            continue  # printed under its step
        else:
            print(f"{kind:>8}  {who}: {text}")


# ---- the web server ------------------------------------------------------------------------------

_agent: Agent | None = None


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/state"):
            state = {"server": SERVER_ID, "bank": bank.BANK, "doc": document.snapshot(), "events": events,
                     "busy": busy.is_set()}
            self._send(json.dumps(state), "application/json")
        elif self.path in SCRIPTS:
            self._send(SCRIPTS[self.path].read_text(encoding="utf-8"), "text/javascript")
        else:
            self._send(PAGE.read_text(encoding="utf-8"), "text/html")

    def do_POST(self):
        if not self.path.startswith("/chat"):
            return self._send('{"error": "not found"}', "application/json", 404)
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        text = str(body.get("text", "")).strip()
        with _starting:
            if not text or busy.is_set():
                return self._send('{"error": "busy or empty"}', "application/json", 409)
            busy.set()  # set before the thread starts, so the next poll already shows the agent as busy
        threading.Thread(target=ask, args=(_agent, text, body.get("selection")), daemon=True).start()
        self._send('{"ok": true}', "application/json")

    def _send(self, body: str, kind: str, status: int = 200):
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        # Without a length, a port-forwarding proxy holds the response open and the page's polling stalls.
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):  # keeps 2.5 polls a second out of the terminal
        pass


def serve(agent: Agent, port: int = PORT) -> None:
    """Serve the page for this agent until Ctrl+C."""
    global _agent
    _agent = agent
    # This machine only, unless WORKSHOP_SERVE asks for the page to be reachable from elsewhere (a remote
    # box behind a port forward). The page has no sign-in, and anyone who reaches it can run the agent.
    host = "0.0.0.0" if os.environ.get("WORKSHOP_SERVE") else "127.0.0.1"
    try:
        httpd = ThreadingHTTPServer((host, port), Handler)
    except OSError as error:
        raise SystemExit(f"Cannot serve on port {port}: {error.strerror}. Stop the other example using it "
                         "(2 and 5.2 share this port) and run again.")
    print(f"Open http://localhost:{port} and ask: Build my November spending report", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
