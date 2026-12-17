"""What if the agent wrote the document while you watched? Example 11's agent plus two document tools, in a browser page."""

import asyncio
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from agents import RunHooks, Runner, function_tool

from agent_workshop import bank
from agent_workshop.chapters import previous

PAGE = Path(__file__).resolve().parent / "page.html"
PORT = 8765

# The document lives on the server; the page polls it, so every tool call shows up as it happens.
doc = {"title": "", "sections": []}
log: list[str] = []
history: list = []
busy = threading.Event()


def set_title(title: str) -> str:
    """Set the document's title. Call this first."""
    doc["title"] = title
    return "title set"


def write_section(heading: str, markdown: str) -> str:
    """Add a section to the document, or replace the section with the same heading. Markdown body;
    tables are allowed. Write one section per call so the reader sees the document grow."""
    for section in doc["sections"]:
        if section["heading"] == heading:
            section["markdown"] = markdown
            return f"replaced {heading}"
    doc["sections"].append({"heading": heading, "markdown": markdown})
    return f"added {heading}"


# Example 11's agent, cloned: same instructions and bank tools, plus the two document tools.
base = previous("11").agent
agent = base.clone(
    instructions=base.instructions
    + " When asked for a document, build it in the document panel: set_title first, then one "
    "write_section call per section. Flag anything unusual you notice, such as duplicates or fees.",
    tools=[*base.tools, function_tool(set_title), function_tool(write_section)],
)


class Trace(RunHooks):
    async def on_tool_start(self, context, agent, tool):
        log.append(f"step  {tool.name}")

    async def on_tool_end(self, context, agent, tool, result):
        log.append(f"      {str(result)[:160]}")


# One event loop for the whole server: the model client binds to the loop it first ran on, so a new
# asyncio.run per question fails from the second question on with "Event loop is closed".
loop = asyncio.new_event_loop()
threading.Thread(target=loop.run_forever, daemon=True).start()


def ask(text: str) -> None:
    global history
    busy.set()
    log.append(f"goal  {text}")
    try:
        run = Runner.run(agent, history + [{"role": "user", "content": text}], hooks=Trace(), max_turns=20)
        result = asyncio.run_coroutine_threadsafe(run, loop).result()
        history = result.to_input_list()
        log.append(f"answer  {result.final_output}")
    except Exception as error:  # shown in the page rather than killing the server mid-demo
        log.append(f"error  {error}")
    finally:
        busy.clear()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/state":
            self._send(json.dumps({"bank": bank.BANK, "doc": doc, "log": log, "busy": busy.is_set()}), "application/json")
        else:
            self._send(PAGE.read_text(encoding="utf-8"), "text/html")

    def do_POST(self):
        text = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["text"]
        threading.Thread(target=ask, args=(text,), daemon=True).start()
        self._send("{}", "application/json")

    def _send(self, body: str, kind: str):
        data = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        # Without a length, a port-forwarding proxy holds the response open and the page's polling stalls.
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def as_markdown() -> str:
    return f"# {doc['title']}\n\n" + "\n\n".join(f"## {s['heading']}\n\n{s['markdown']}" for s in doc["sections"])


if __name__ == "__main__":
    if sys.stdin.isatty() or os.environ.get("WORKSHOP_SERVE"):  # WORKSHOP_SERVE: run the page on a remote box
        print(f"Open http://localhost:{PORT} and ask: build my November spending report")
        ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
    else:  # `workshop run --all`: build one document and print it
        ask("Build my November spending report.")
        print("\n".join(log[:-1]))
        print("\n" + as_markdown())
