"""Acquire small fixed original source files only, never weights or remote execution."""
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".references/moonshot-primary/Kimi-Linear"

def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "llm-from-zero primary reading"}), timeout=45) as response:
        return response.read()

history_url = "https://api.github.com/repos/fla-org/flash-linear-attention/commits?path=fla/ops/kda/naive.py&until=2025-11-01T00:00:00Z&per_page=1"
history = json.loads(fetch(history_url))
if not history:
    raise RuntimeError("No release-era KDA reference revision found")
commit = history[0]["sha"]
directory = CACHE / "fla-reference" / commit
directory.mkdir(parents=True, exist_ok=True)
(directory / "selected-history.json").write_text(json.dumps(history, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
paths = ["fla/ops/kda/naive.py", "fla/layers/kda.py", "fla/ops/kda/gate.py", "fla/ops/kda/__init__.py"]
files = []
for path in paths:
    url = f"https://raw.githubusercontent.com/fla-org/flash-linear-attention/{commit}/{path}"
    destination = directory / path
    if destination.exists():
        raise FileExistsError(destination)
    data = fetch(url)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    files.append({"path": path, "url": url, "cache": destination.relative_to(ROOT).as_posix(),
                  "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "state": "acquired_not_read"})
manifest = {"repository": "fla-org/flash-linear-attention", "commit": commit, "commit_date": history[0]["commit"]["committer"]["date"],
            "selection": "Latest commit touching KDA naive reference no later than 2025-11-01; isolate release-era method from later K3 changes.",
            "history_url": history_url, "acquired_date": "2026-09-20", "files": files}
(ROOT / "research/manifests/kimi-linear-fla-reference.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(manifest, ensure_ascii=False, indent=2))
