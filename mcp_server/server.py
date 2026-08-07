"""MCP server (stdio). Run: python -m mcp_server.server"""
from mcp.server.fastmcp import FastMCP

from mcp_server import tools

server = FastMCP("autonomous-qa")
for name in tools.__all__:
    server.tool()(getattr(tools, name))

if __name__ == "__main__":
    server.run()
