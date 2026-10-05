"""Fetch exactly two referenced teaching figures at the inherited cookbook commit."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-rerank-sources/cookbook-images"
BASE.mkdir(parents=True, exist_ok=True)
REV = "92440ede735a6c450228cb924a5ee488a6ae6415"


def fetch(name):
    upstream = "content/选修-Large Language Models with Semantic Search/images/" + name
    url = "https://raw.githubusercontent.com/datawhalechina/llm-cookbook/" + REV + "/" + urllib.parse.quote(upstream)
    result = {"repository": "datawhalechina/llm-cookbook", "commit": REV, "upstream_path": upstream, "url": url}
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 book-source-research"})
        with urllib.request.urlopen(request, timeout=40) as response:
            raw = response.read(10 * 1024 * 1024 + 1)
        assert len(raw) <= 10 * 1024 * 1024 and raw.startswith(b"\x89PNG\r\n\x1a\n")
        target = BASE / name
        with target.open("xb") as stream:
            stream.write(raw)
        result.update(path=target.relative_to(ROOT).as_posix(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                      git_blob_sha1=hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
                      status="downloaded_not_viewed")
    except Exception as exc:
        result.update(status="failed", error=type(exc).__name__ + ": " + str(exc))
    return result


with ThreadPoolExecutor(max_workers=2) as pool:
    results = list(pool.map(fetch, ["5-1.png", "5-2.png"]))
with (BASE / "acquisition-v1.json").open("xb") as stream:
    stream.write((json.dumps(results, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps(results, ensure_ascii=False, indent=2))
