"""The same two functions, published as an MCP server any client can discover (this script, Copilot, Claude)."""

from mcp.server.mcpserver import MCPServer

from agent_workshop import market

server = MCPServer("market-data")
server.tool()(market.list_changes)
server.tool()(market.lookup_product)

if __name__ == "__main__":
    server.run()  # stdio by default
