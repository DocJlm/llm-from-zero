"""Download only the four referenced notebook figures from the pinned upstream commit."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
from urllib.parse import quote
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT / "research/manifests/datawhalechina--llm-cookbook.json").read_text(encoding="utf-8"))
prefix = "content/选修-Large Language Models with Semantic Search/images/"
wanted = {prefix + f"2-{i}.png" for i in range(1, 5)}
entries = [row for row in manifest["files"] if row["path"] in wanted]
assert len(entries) == 4


def acquire(entry):
    relative = entry["path"]
    url = "https://raw.githubusercontent.com/datawhalechina/llm-cookbook/" + manifest["commit"] + "/" + quote(relative, safe="/")
    target = ROOT / ".references/datawhalechina/llm-cookbook" / relative
    assert not target.exists(), "Do not overwrite source snapshot"
    with urllib.request.urlopen(url, timeout=25) as response:
        raw = response.read()
    git_blob = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
    assert len(raw) == entry["bytes"] and git_blob == entry["blob_sha"], relative
    assert raw.startswith(b"\x89PNG\r\n\x1a\n")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(raw)
    return {"repository": manifest["repository"], "commit": manifest["commit"], "upstream_path": relative,
            "path": target.relative_to(ROOT).as_posix(), "url": url, "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(), "git_blob_sha1": git_blob,
            "status": "downloaded_hash_verified_not_yet_viewed"}


with ThreadPoolExecutor(max_workers=4) as pool:
    rows = list(pool.map(acquire, entries))
target = ROOT / ".references/application-sparse-sources/cookbook-figures-acquisition.json"
with target.open("xb") as stream:
    stream.write((json.dumps(rows, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps([{k: row[k] for k in ["upstream_path", "bytes", "sha256"]} for row in rows], ensure_ascii=False))
