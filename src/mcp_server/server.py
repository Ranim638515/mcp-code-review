from mcp.server.fastmcp import FastMCP

mcp = FastMCP("code-review-server")

@mcp.tool()
def ping() -> str:
    """Verifie que le serveur MCP repond."""
    return "pong"

if __name__ == "__main__":
    mcp.run()
