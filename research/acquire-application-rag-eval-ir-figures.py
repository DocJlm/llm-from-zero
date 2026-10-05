"""Cache only the four referenced IR-book plots and its nDCG formula image."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / ".references/application-rag-eval-sources/irbook-images"
DEST.mkdir(exist_ok=False)
records = []
for name in ("img532.png", "img537.png", "img546.png", "img552.png", "img530.png"):
    url = "https://nlp.stanford.edu/IR-book/html/htmledition/" + name
    with urllib.request.urlopen(url, timeout=40) as response:
        raw = response.read(2 * 1024 * 1024 + 1)
    assert len(raw) <= 2 * 1024 * 1024 and raw.startswith(b"\x89PNG\r\n\x1a\n")
    path = DEST / name
    path.write_bytes(raw)
    records.append({"path": path.relative_to(ROOT).as_posix(), "url": url, "bytes": len(raw),
                    "sha256": hashlib.sha256(raw).hexdigest()})
with (DEST.parent / "irbook-figure-acquisition.json").open("xb") as stream:
    stream.write((json.dumps({"date": datetime.now(timezone.utc).isoformat(), "files": records,
                             "status": "downloaded_only"}, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"figures_and_formula": len(records)}))
