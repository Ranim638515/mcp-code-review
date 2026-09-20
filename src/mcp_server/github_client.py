import httpx
from src.common.config import GITHUB_TOKEN, GITHUB_REPO

BASE_URL = "https://api.github.com"
HEADERS = {
    "Authorization": f"Bearer {GITHUB_TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}

def get(path: str, params: dict | None = None, accept: str | None = None):
    headers = dict(HEADERS)
    if accept:
        headers["Accept"] = accept
    url = f"{BASE_URL}/repos/{GITHUB_REPO}{path}"
    with httpx.Client(timeout=20) as client:
        r = client.get(url, headers=headers, params=params)
        r.raise_for_status()
        return r

def post(path: str, json: dict):
    url = f"{BASE_URL}/repos/{GITHUB_REPO}{path}"
    with httpx.Client(timeout=20) as client:
        r = client.post(url, headers=HEADERS, json=json)
        r.raise_for_status()
        return r

def get_file_at_ref(path: str, ref: str) -> str:
    """Contenu brut d'un fichier à une référence donnée (branche ou SHA)."""
    url = f"{BASE_URL}/repos/{GITHUB_REPO}/contents/{path}"
    headers = dict(HEADERS)
    headers["Accept"] = "application/vnd.github.raw+json"
    with httpx.Client(timeout=20) as client:
        r = client.get(url, headers=headers, params={"ref": ref})
        r.raise_for_status()
        return r.text