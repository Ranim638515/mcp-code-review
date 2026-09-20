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

MAX_DIFF_CHARS = 50_000  # limite pour ne pas saturer l'agent

@mcp.tool()
def get_pr_files(pr_number: int) -> list[dict]:
    """Liste les fichiers modifiés par une PR (nom, statut, +/- lignes)."""
    if pr_number < 1:
        raise ValueError("pr_number doit être positif")
    r = github_client.get(f"/pulls/{pr_number}/files", params={"per_page": 100})
    return [
        {"filename": f["filename"], "status": f["status"],
         "additions": f["additions"], "deletions": f["deletions"]}
        for f in r.json()
    ]

@mcp.tool()
def get_pr_diff(pr_number: int) -> str:
    """Renvoie le diff complet d'une PR (tronqué à 50 000 caractères)."""
    if pr_number < 1:
        raise ValueError("pr_number doit être positif")
    r = github_client.get(
        f"/pulls/{pr_number}",
        accept="application/vnd.github.v3.diff",
    )
    diff = r.text
    if len(diff) > MAX_DIFF_CHARS:
        return diff[:MAX_DIFF_CHARS] + "\n[... diff tronqué ...]"
    return diff

if __name__ == "__main__":
    mcp.run()