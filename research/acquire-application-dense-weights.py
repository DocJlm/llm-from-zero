"""Download exactly the fixed public safetensors artifact; verify before making it available."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-dense-sources"
metadata = json.loads((BASE / "bge-model-metadata.json").read_text(encoding="utf-8"))
commit = metadata["sha"]
entry = next(row for row in metadata["siblings"] if row["rfilename"] == "model.safetensors")
assert commit == "7999e1d3359715c523056ef9478215996d62a620"
assert entry["lfs"]["sha256"] == "354763b9b1357bc9c44f62c6be2276321081ed2567773608c0d0785b61d5a026"
target = BASE / "bge-small-zh-v1.5/model.safetensors"
partial = target.with_suffix(".safetensors.partial")
assert not target.exists() and not partial.exists(), "Inspect existing artifact; do not overwrite or restart implicitly"
url = f"https://huggingface.co/BAAI/bge-small-zh-v1.5/resolve/{commit}/model.safetensors"
request = urllib.request.Request(url, headers={"User-Agent": "book-reproducibility-research"})
digest = hashlib.sha256()
count = 0
with urllib.request.urlopen(request, timeout=45) as response, partial.open("xb") as stream:
    while chunk := response.read(1024 * 1024):
        count += len(chunk)
        assert count <= entry["size"], "Unexpected oversize payload"
        digest.update(chunk)
        stream.write(chunk)
assert count == entry["size"] and digest.hexdigest() == entry["lfs"]["sha256"]
partial.rename(target)
record = {"acquired_utc": datetime.now(timezone.utc).isoformat(), "model_id": metadata["id"],
          "commit": commit, "source_url": url, "path": target.relative_to(ROOT).as_posix(),
          "bytes": count, "sha256": digest.hexdigest(), "format": "safetensors",
          "scope": "Only file acquisition and SHA verification; no tensor loading, inference or training.",
          "model_executed": False}
with (BASE / "weights-acquisition-v1.json").open("xb") as stream:
    stream.write((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps(record, ensure_ascii=False))
