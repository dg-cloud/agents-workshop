"""Connect to an MCP server over stdio and expose its tools to the synchronous agent loop."""

from __future__ import annotations

import asyncio
import threading

from mcp import Client, StdioServerParameters

from agent_workshop.tools import Tool


class McpTools:
    """`with McpTools("python", "server.py") as tools:` gives a list of Tool for run_agent.

    The MCP client is async and must open and close in the same task, so one background task owns the
    connection for its whole life and tool calls are handed to it from the loop's thread.
    """

    def __init__(self, command: str, *args: str) -> None:
        self.params = StdioServerParameters(command=command, args=list(args))
        self.loop = asyncio.new_event_loop()
        self.ready = threading.Event()
        self.tools: list[Tool] = []
        self.error: BaseException | None = None

    def __enter__(self) -> list[Tool]:
        self.thread = threading.Thread(target=self.loop.run_until_complete, args=(self._serve(),), daemon=True)
        self.thread.start()
        self.ready.wait()
        if self.error:
            raise self.error
        return self.tools

    def __exit__(self, *exc) -> None:
        self.loop.call_soon_threadsafe(self.stop.set)
        self.thread.join(timeout=10)

    async def _serve(self) -> None:
        self.stop = asyncio.Event()
        try:
            async with Client(self.params) as client:
                self.client = client
                listed = await client.list_tools()
                self.tools = [Tool(t.name, t.description or "", t.input_schema, self._caller(t.name)) for t in listed.tools]
                self.ready.set()
                await self.stop.wait()
        except BaseException as exc:
            self.error = exc
            self.ready.set()

    def _caller(self, name: str):
        def call(**args) -> str:
            future = asyncio.run_coroutine_threadsafe(self.client.call_tool(name, args), self.loop)
            result = future.result(timeout=60)
            return "\n".join(getattr(block, "text", "") for block in result.content)

        return call
