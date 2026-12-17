"""The bank's tools published once as an MCP server, so any assistant can discover them: our agent, Copilot, Claude."""

from mcp.server.mcpserver import MCPServer

from agent_workshop import bank

server = MCPServer(f"{bank.BANK} tools")
server.tool()(bank.get_accounts)
server.tool()(bank.get_transactions)

if __name__ == "__main__":
    server.run()  # stdio by default
