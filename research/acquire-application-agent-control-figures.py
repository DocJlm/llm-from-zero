"""Download the eight inline article diagrams from already saved HTML URLs."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-agent-control-sources"
PREP = json.loads((BASE / "preparation.json").read_text(encoding="utf-8"))
TARGET = BASE / "article-figures.json"
assert not TARGET.exists()
urls = [parse_qs(urlparse(i["src"]).query)["url"][0]
        for i in PREP["article_images"] if i["src"].startswith("/_next/image?")]
assert len(urls) == 8 and len(set(urls)) == 8


def acquire(item):
    i, url = item
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as response:
        raw = response.read()
    assert raw.startswith(b"\x89PNG\r\n\x1a\n")
    path = BASE / f"article-diagram-{i:02d}.png"
    return path, raw, {"path": path.relative_to(ROOT).as_posix(), "url": url, "bytes": len(raw),
                      "sha256": hashlib.sha256(raw).hexdigest(), "status": "acquired_not_yet_viewed"}


with ThreadPoolExecutor(max_workers=4) as pool:
    result = list(pool.map(acquire, enumerate(urls, 1)))
for path, raw, _ in result:
    with path.open("xb") as stream:
        stream.write(raw)
data = {"date": datetime.now(timezone.utc).isoformat(), "records": [r[2] for r in result],
        "excluded": "Decorative leading SVG mark; not an article mechanism diagram."}
TARGET.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"downloaded_diagrams": len(result), "viewing": "not_yet"}, ensure_ascii=False))
