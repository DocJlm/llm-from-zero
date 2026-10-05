"""Acquire original Agent sources; download is not a reading-completion claim."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / ".references/application-agent-control-sources"
MANIFEST = ROOT / "research/manifests/application-agent-control-acquisition.json"
assert not MANIFEST.exists()
SOURCES = [
    ("react-2210.03629v3.pdf", "https://arxiv.org/pdf/2210.03629v3", "pdf"),
    ("reflexion-neurips2023.pdf", "https://proceedings.nips.cc/paper_files/paper/2023/file/1b44b878bb782e6954cd888628510e90-Paper-Conference.pdf", "pdf"),
    ("building-effective-agents.html", "https://www.anthropic.com/engineering/building-effective-agents", "html"),
    ("react-arxiv-metadata.html", "https://arxiv.org/abs/2210.03629v3", "html"),
]


def acquire(item):
    name, url, kind = item
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (book source verification)"})
    with urllib.request.urlopen(request, timeout=45) as response:
        raw = response.read()
        final_url = response.url
        content_type = response.headers.get("Content-Type")
    assert raw.startswith(b"%PDF-") if kind == "pdf" else b"<html" in raw[:5000].lower()
    return name, raw, {"path": (DEST / name).relative_to(ROOT).as_posix(),
                       "url": url, "resolved_url": final_url, "content_type": content_type,
                       "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                       "acquired_utc": datetime.now(timezone.utc).isoformat(),
                       "reading_status": "acquired_not_yet_read"}


with ThreadPoolExecutor(max_workers=4) as pool:
    results = list(pool.map(acquire, SOURCES))
DEST.mkdir(parents=True, exist_ok=True)
for name, raw, record in results:
    with (DEST / name).open("xb") as stream:
        stream.write(raw)
data = {"schema_version": "agent-control-source-acquisition-v1",
        "records": [r[2] for r in results],
        "scope": "Original snapshots only; actual reading and image inspection are tracked separately.",
        "execution": "No upstream programs, model, paid API or cloud compute executed."}
with MANIFEST.open("xb") as stream:
    stream.write((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps(data, ensure_ascii=False, indent=2))
