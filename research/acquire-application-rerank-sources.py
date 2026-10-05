"""Pin the adopted ranking papers and model metadata; no weights or inference."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-rerank-sources"
BASE.mkdir(parents=True, exist_ok=True)


def fetch(row):
    name, url, expected = row
    result = {"name": name, "url": url, "attempted_utc": datetime.now(timezone.utc).isoformat(),
              "reading_status": "acquisition_only"}
    path = BASE / name
    try:
        assert not path.exists(), "Do not replace fixed bytes"
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 book-source-research"})
        with urllib.request.urlopen(request, timeout=45) as response:
            raw = response.read(64 * 1024 * 1024 + 1)
            assert len(raw) <= 64 * 1024 * 1024, "Small-source limit exceeded"
            result.update(http_status=response.status, final_url=response.url,
                          content_type=response.headers.get("Content-Type"))
        if name.endswith(".pdf"):
            assert raw.startswith(b"%PDF")
        if expected:
            assert len(raw) == expected["size"]
            if expected.get("lfs"):
                assert hashlib.sha256(raw).hexdigest() == expected["lfs"]["sha256"]
            else:
                git_blob = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
                assert git_blob == expected["blobId"]
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
        result.update(status="downloaded_not_read", path=path.relative_to(ROOT).as_posix(),
                      bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    except Exception as exc:
        result.update(status="failed", error=type(exc).__name__ + ": " + str(exc))
    return result


rows = [
    ("rrf-sigir-2009.pdf", "https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf", None),
    ("bert-reranking-v5.pdf", "https://arxiv.org/pdf/1901.04085v5", None),
    ("bge-reranker-metadata.json", "https://huggingface.co/api/models/BAAI/bge-reranker-base?blobs=true", None),
]
with ThreadPoolExecutor(max_workers=3) as pool:
    results = list(pool.map(fetch, rows))
metadata = json.loads((BASE / "bge-reranker-metadata.json").read_text(encoding="utf-8"))
revision = metadata["sha"]
available = {row["rfilename"]: row for row in metadata["siblings"]}
wanted = ["README.md", "config.json", "tokenizer_config.json", "special_tokens_map.json", "tokenizer.json", "sentencepiece.bpe.model"]
rows = [(f"bge-reranker-base/{name}", f"https://huggingface.co/BAAI/bge-reranker-base/resolve/{revision}/{name}", available[name])
        for name in wanted if name in available]
with ThreadPoolExecutor(max_workers=3) as pool:
    results.extend(pool.map(fetch, rows))
model = {"id": metadata["id"], "revision": revision, "last_modified": metadata.get("lastModified"),
         "missing_wanted": [name for name in wanted if name not in available],
         "weight_metadata": [row for row in metadata["siblings"] if row["rfilename"] == "model.safetensors"],
         "weights_downloaded": False, "inference_performed": False}
record = {"date": "2026-10-06", "sources": results, "model": model, "scope": "Acquisition only. No read status inferred."}
with (BASE / "acquisition-v1.json").open("xb") as stream:
    stream.write((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"sources": [{k: r[k] for k in ["name", "status", "bytes", "sha256", "error"] if k in r} for r in results],
                  "model": model}, ensure_ascii=False, indent=2))
