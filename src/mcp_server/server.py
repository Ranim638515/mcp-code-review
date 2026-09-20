from mcp.server.fastmcp import FastMCP
from src.mcp_server import github_client

mcp = FastMCP("code-review-server")

@mcp.tool()
def ping() -> str:
    """Vérifie que le serveur MCP répond."""
    return "pong"

@mcp.tool()
def list_pull_requests(state: str = "open") -> list[dict]:
    """Liste les pull requests du dépôt (state: open, closed ou all)."""
    if state not in ("open", "closed", "all"):
        raise ValueError("state doit être open, closed ou all")
    r = github_client.get("/pulls", params={"state": state, "per_page": 30})
    return [
        {"number": p["number"], "title": p["title"],
         "author": p["user"]["login"], "branch": p["head"]["ref"]}
        for p in r.json()
    ]

if __name__ == "__main__":
    mcp.run()