from mcp.server.fastmcp import FastMCP

mcp = FastMCP("code-review-server")

@mcp.tool()
def ping() -> str:
    """Vérifie que le serveur MCP répond."""
    return "pong"

if __name__ == "__main__":
    mcp.run()