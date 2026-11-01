from mcp.server.fastmcp import FastMCP
from src.mcp_server import github_client, analyzers

mcp = FastMCP("code-review-server")

MAX_DIFF_CHARS = 50_000  # limite pour ne pas saturer l'agent
MAX_COMMENT_CHARS = 5_000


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


@mcp.tool()
def list_issues(state: str = "open") -> list[dict]:
    """Liste les issues du dépôt (state: open, closed ou all). Lecture seule."""
    if state not in ("open", "closed", "all"):
        raise ValueError("state doit être open, closed ou all")
    r = github_client.get("/issues", params={"state": state, "per_page": 30})
    return [
        {"number": i["number"], "title": i["title"], "author": i["user"]["login"]}
        for i in r.json()
        if "pull_request" not in i  # l'API renvoie aussi les PR : on les exclut
    ]


@mcp.tool()
def get_workflow_runs(limit: int = 10) -> list[dict]:
    """Liste les derniers runs GitHub Actions (statut et conclusion)."""
    limit = max(1, min(limit, 30))
    r = github_client.get("/actions/runs", params={"per_page": limit})
    return [
        {"id": w["id"], "name": w["name"], "status": w["status"],
         "conclusion": w["conclusion"], "branch": w["head_branch"]}
        for w in r.json().get("workflow_runs", [])
    ]


@mcp.tool()
def post_pr_comment(pr_number: int, body: str) -> dict:
    """Poste un commentaire sur une PR. Action d'écriture : à utiliser avec précaution."""
    if pr_number < 1:
        raise ValueError("pr_number doit être positif")
    if not body.strip():
        raise ValueError("le commentaire est vide")
    body = body[:MAX_COMMENT_CHARS]
    r = github_client.post(f"/issues/{pr_number}/comments", json={"body": body})
    return {"id": r.json()["id"], "url": r.json()["html_url"]}

@mcp.tool()
def run_bandit(pr_number: int) -> list[dict]:
    """Analyse statique Bandit des fichiers Python d'une PR (le code n'est jamais exécuté)."""
    if pr_number < 1:
        raise ValueError("pr_number doit être positif")
    return analyzers.bandit_scan_pr(pr_number)

if __name__ == "__main__":
    mcp.run()