import json
import subprocess
import sys
import tempfile
from pathlib import Path

from src.mcp_server import github_client

MAX_FILES = 30
MAX_FILE_CHARS = 200_000


def _pr_head_sha(pr_number: int) -> str:
    return github_client.get(f"/pulls/{pr_number}").json()["head"]["sha"]


def bandit_scan_pr(pr_number: int) -> list[dict]:
    sha = _pr_head_sha(pr_number)
    files = github_client.get(
        f"/pulls/{pr_number}/files", params={"per_page": 100}
    ).json()
    py_files = [
        f["filename"] for f in files
        if f["filename"].endswith(".py") and f["status"] != "removed"
    ][:MAX_FILES]
    if not py_files:
        return []

    findings: list[dict] = []
    with tempfile.TemporaryDirectory() as tmp:
        for name in py_files:
            content = github_client.get_file_at_ref(name, sha)[:MAX_FILE_CHARS]
            # Nom sûr : on aplatit le chemin, jamais de chemin fourni tel quel
            safe = name.replace("/", "__").replace("\\", "__")
            (Path(tmp) / safe).write_text(content, encoding="utf-8")

        result = subprocess.run(
            [sys.executable, "-m", "bandit", "-r", tmp, "-f", "json", "-q"],
            capture_output=True, text=True, timeout=120,
        )
        # Bandit retourne 1 quand il trouve des problèmes : c'est normal
        if not result.stdout.strip():
            raise RuntimeError(f"Bandit a échoué : {result.stderr[:500]}")
        if not result.stdout.strip():
            raise RuntimeError(f"Bandit a échoué : {result.stderr[:500]}")
        data = json.loads(result.stdout)
        if data.get("errors"):
            raise RuntimeError(f"Bandit n'a pas pu analyser : {data['errors']}")        
        for issue in data.get("results", []):
            original = Path(issue["filename"]).name.replace("__", "/")
            findings.append({
                "tool": "bandit",
                "file": original,
                "line": issue["line_number"],
                "test_id": issue["test_id"],
                "severity": issue["issue_severity"],
                "confidence": issue["issue_confidence"],
                "message": issue["issue_text"],
                "cwe": issue.get("issue_cwe", {}).get("id"),
            })
    return findings