"""Pin the historical wrapper named in the model metadata; download only selected source."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-dense-sources/st-v2.2.2"
BASE.mkdir(exist_ok=True)


def request(url):
    req = urllib.request.Request(url, headers={"User-Agent": "book-source-research"})
    with urllib.request.urlopen(req, timeout=35) as response:
        return response.read(), response.url


api_url = "https://api.github.com/repos/huggingface/sentence-transformers/commits/v2.2.2"
meta, final_url = request(api_url)
commit = json.loads(meta)["sha"]
meta_path = BASE / "commit-metadata.json"
with meta_path.open("xb") as stream:
    stream.write(meta)
paths = ["sentence_transformers/models/Transformer.py", "sentence_transformers/models/Normalize.py",
         "sentence_transformers/SentenceTransformer.py"]


def fetch(path):
    url = f"https://raw.githubusercontent.com/huggingface/sentence-transformers/{commit}/{path}"
    raw, final = request(url)
    target = BASE / path
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(raw)
    return {"upstream_path": path, "path": target.relative_to(ROOT).as_posix(),
            "url": url, "final_url": final, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "status": "downloaded_not_read"}


with ThreadPoolExecutor(max_workers=3) as pool:
    records = list(pool.map(fetch, paths))
record = {"acquired_utc": datetime.now(timezone.utc).isoformat(),
          "repository": "huggingface/sentence-transformers", "tag": "v2.2.2", "commit": commit,
          "metadata": {"url": api_url, "final_url": final_url, "bytes": len(meta),
                       "sha256": hashlib.sha256(meta).hexdigest()},
          "files": records, "library_installed": False, "library_executed": False}
with (BASE / "acquisition.json").open("xb") as stream:
    stream.write((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps(record, ensure_ascii=False))
