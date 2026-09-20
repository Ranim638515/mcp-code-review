import os
from dotenv import load_dotenv

load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
GITHUB_REPO = os.getenv("GITHUB_REPO", "")

if not GITHUB_TOKEN or not GITHUB_REPO:
    raise RuntimeError("GITHUB_TOKEN et GITHUB_REPO doivent être définis dans .env")