"""Acquire exactly one pinned safetensors file, verifying before final rename."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-rerank-sources/bge-reranker-base"
revision = "2cfc18c9415c912f9d8155881c133215df768a70"
expected_bytes = 1112206140
expected_sha = "ced967c45fd1902eb92716c9ceeca7c95a936770ea9db611f5a841b926e33fbd"
target = BASE / "model.safetensors"
partial = BASE / "model.safetensors.acquire-v1.part"
report = ROOT / "research/application-rerank-weights-acquisition.json"
assert not target.exists() and not partial.exists() and not report.exists()
metadata = json.loads((BASE.parent / "bge-reranker-metadata.json").read_text(encoding="utf-8"))
assert metadata["sha"] == revision
entry = next(row for row in metadata["siblings"] if row["rfilename"] == "model.safetensors")
assert entry["size"] == expected_bytes and entry["lfs"]["sha256"] == expected_sha
url = f"https://huggingface.co/BAAI/bge-reranker-base/resolve/{revision}/model.safetensors"
started = datetime.now(timezone.utc).isoformat()
then = time.monotonic()
print("Downloading pinned bge-reranker-base safetensors; no model loading.", flush=True)
result = {"url": url, "revision": revision, "expected_bytes": expected_bytes, "expected_sha256": expected_sha, "started_utc": started}
try:
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 book-source-research"})
    hasher = hashlib.sha256()
    received = 0
    next_progress = 128 * 1024 * 1024
    with urllib.request.urlopen(request, timeout=45) as response, partial.open("xb") as stream:
        result["http_status"] = response.status
        while chunk := response.read(4 * 1024 * 1024):
            received += len(chunk)
            assert received <= expected_bytes, "Unexpected excess weight bytes"
            stream.write(chunk)
            hasher.update(chunk)
            if received >= next_progress:
                print(json.dumps({"received_bytes": received, "expected_bytes": expected_bytes}), flush=True)
                next_progress += 128 * 1024 * 1024
    assert received == expected_bytes and hasher.hexdigest() == expected_sha
    partial.rename(target)
    result.update(status="downloaded_sha_verified_not_loaded", path=target.relative_to(ROOT).as_posix(),
                  bytes=received, sha256=hasher.hexdigest())
except Exception as exc:
    result.update(status="failed_partial_preserved", error=type(exc).__name__ + ": " + str(exc),
                  partial_bytes=partial.stat().st_size if partial.exists() else 0)
result.update(finished_utc=datetime.now(timezone.utc).isoformat(), elapsed_seconds=time.monotonic()-then,
              model_loading=False, model_inference=False)
with report.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(result, stream, ensure_ascii=False, indent=2)
    stream.write("\n")
print(json.dumps(result, ensure_ascii=False))
raise SystemExit(0 if result["status"] == "downloaded_sha_verified_not_loaded" else 1)
