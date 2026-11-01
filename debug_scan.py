import subprocess, sys, tempfile
from pathlib import Path
from src.mcp_server import github_client as g

pr = g.get("/pulls/1").json()
print("état PR :", pr["state"], "| merged :", pr["merged"], "| sha :", pr["head"]["sha"][:8])

files = g.get("/pulls/1/files").json()
print("fichiers :", [(f["filename"], f["status"]) for f in files])

for f in files:
    if f["filename"].endswith(".py"):
        content = g.get_file_at_ref(f["filename"], pr["head"]["sha"])
        print("--- contenu de", f["filename"], "(", len(content), "caractères ) ---")
        print(content)
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "app.py").write_text(content, encoding="utf-8")
            r = subprocess.run(
                [sys.executable, "-m", "bandit", "-r", tmp, "-f", "json"],
                capture_output=True, text=True,
            )
            print("code retour :", r.returncode)
            print("stdout (300 premiers car.) :", r.stdout[:300])
            print("stderr (300 derniers car.) :", r.stderr[-300:])