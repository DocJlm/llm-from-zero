"""Fetch only fixed, hash-verified source/data files; never model checkpoints."""
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "research/manifests/multimodal-asr-whisper-code-v1.json"


def runtime_manifest():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    # The original rules-only manifest omits the Mel filter needed by audio.py.
    # Its fixed identity was independently recorded in Lab104 and MODEL_PROTOCOL_V1.md.
    name = "whisper/assets/mel_filters.npz"
    manifest["files"].append({
        "name": name,
        "local_path": ".references/multimodal-audio/whisper/code/" + name,
        "url": "https://raw.githubusercontent.com/openai/whisper/" + manifest["commit"] + "/" + name,
        "bytes": 4271,
        "sha256": "7450ae70723a5ef9d341e3cee628c7cb0177f36ce42c44b7ed2bf3325f0f6d4c",
    })
    return manifest


def fetch():
    manifest = runtime_manifest()
    cache_root = (ROOT / ".references").resolve()
    count = 0
    downloaded = []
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
            downloaded.append(record["name"])
        count += 1
    print(json.dumps({"verified": count, "downloaded": downloaded, "weights_downloaded": False}))


if __name__ == "__main__":
    fetch()
