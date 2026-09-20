"""Acquire only selected official source files; never execute them."""
from pathlib import Path
import datetime
import hashlib
import json
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/modern-architectures/moe-mtp/switch-code"
BASE.mkdir(parents=True, exist_ok=True)

def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "llm-from-zero-research"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()

metadata_path = BASE / "commit.json"
if not metadata_path.exists():
    metadata_path.write_bytes(fetch("https://api.github.com/repos/tensorflow/mesh/commits/master"))
metadata = json.loads(metadata_path.read_text(encoding="utf8"))
commit = metadata["sha"]
rows = []
for relative in ["mesh_tensorflow/transformer/moe.py", "mesh_tensorflow/ops.py", "LICENSE"]:
    path = BASE / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://raw.githubusercontent.com/tensorflow/mesh/{commit}/{relative}"
    if not path.exists():
        path.write_bytes(fetch(url))
    rows.append({"path": str(path.relative_to(ROOT)), "repository": "tensorflow/mesh", "commit": commit,
                 "url": url, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "status": "acquired_not_read"})
target = ROOT / "research/manifests/moe-mtp-switch-code.json"
target.write_text(json.dumps({"acquired_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), "commit": commit, "commit_date": metadata["commit"]["committer"]["date"], "sources": rows}, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
print(json.dumps({"commit": commit, "files": len(rows)}, ensure_ascii=False))
