"""Download only four figure files explicitly linked in the selected fixed HTML."""
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import urllib.request

root = Path(__file__).resolve().parents[1]
base = root / ".references/application-sparse-sources"
selected = [("iir-inverted.html", "img54.png"), ("iir-idf.html", "img403.png"),
            ("iir-idf.html", "img405.png"), ("iir-tfidf.html", "img409.png")]
rows = []
for page, name in selected:
    assert f'SRC="{name}"' in (base / page).read_text(encoding="utf-8")
    url = "https://nlp.stanford.edu/IR-book/html/htmledition/" + name
    with urllib.request.urlopen(url, timeout=25) as response:
        raw = response.read()
    assert raw.startswith(b"\x89PNG")
    target = base / ("iir-" + name)
    with target.open("xb") as stream:
        stream.write(raw)
    rows.append({"source_page": page, "url": url, "path": target.relative_to(root).as_posix(),
                 "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                 "status": "downloaded_not_yet_viewed"})
with (base / "acquisition-iir-figures-v1.json").open("xb") as stream:
    stream.write((json.dumps(rows, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps(rows, ensure_ascii=False))
