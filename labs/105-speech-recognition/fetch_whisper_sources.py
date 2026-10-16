"""Fetch only fixed, hash-verified source/data files; never model checkpoints."""
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "research/manifests/multimodal-asr-whisper-code-v1.json"


def fetch():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    cache_root = (ROOT / ".references").resolve()
    count = 0
    for record in manifest["files"]:
        target = (ROOT / record["local_path"]).resolve()
        if not target.is_relative_to(cache_root):
            raise ValueError("Source destination must stay inside .references")
        prefix = "https://raw.githubusercontent.com/openai/whisper/" + manifest["commit"] + "/"
        if not record["url"].startswith(prefix):
            raise ValueError("Source URL is not the fixed official commit")
        if target.exists():
            data = target.read_bytes()
        else:
            with urllib.request.urlopen(record["url"], timeout=45) as response:
                data = response.read()
        if len(data) != record["bytes"] or hashlib.sha256(data).hexdigest() != record["sha256"]:
            raise ValueError("Source identity differs: " + record["name"])
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        count += 1
    print(json.dumps({"verified": count, "weights_downloaded": False}))


if __name__ == "__main__":
    fetch()
