"""Acquire small primary-source files; never download model weights."""
from pathlib import Path
from urllib.request import Request, urlopen
import datetime
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".references/capability-project-v1"
MANIFEST = ROOT / "research/manifests/capability-project-sources-v1.json"
REVISION = "c1899de289a04d12100db370d81485cdf75e47ca"
assert not OUT.exists() and not MANIFEST.exists()
OUT.mkdir()
files = []


def fetch(name, url):
    request = Request(url, headers={"User-Agent": "llm-from-zero-primary-research/1.0"})
    with urlopen(request, timeout=45) as response:
        data = response.read(2_000_001)
        if len(data) > 2_000_000:
            raise ValueError("metadata/source download exceeds 2MB limit")
        final_url = response.url
    destination = OUT / name
    destination.write_bytes(data)
    files.append({
        "path": destination.relative_to(ROOT).as_posix(),
        "url": url, "final_url": final_url, "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "acquired_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "reading_status": "acquired_not_credited_as_read",
    })
    return data


api = json.loads(fetch("qwen-api.json",
    f"https://huggingface.co/api/models/Qwen/Qwen3-0.6B/revision/{REVISION}?blobs=true"))
assert api["sha"] == REVISION
for name in ["README.md", "LICENSE", "config.json", "generation_config.json", "tokenizer_config.json"]:
    fetch("qwen-" + name, f"https://huggingface.co/Qwen/Qwen3-0.6B/resolve/{REVISION}/{name}")
for local, url in [
    ("peft-lora.md", "https://raw.githubusercontent.com/huggingface/peft/v0.17.1/docs/source/developer_guides/lora.md"),
    ("peft-layer.py", "https://raw.githubusercontent.com/huggingface/peft/v0.17.1/src/peft/tuners/lora/layer.py"),
    ("qwen3-modeling.py", "https://raw.githubusercontent.com/huggingface/transformers/v4.57.1/src/transformers/models/qwen3/modeling_qwen3.py"),
    ("learns-forgets-v2.html", "https://arxiv.org/html/2405.09673v2"),
]:
    fetch(local, url)
weights = next(f for f in api["siblings"] if f["rfilename"] == "model.safetensors")
record = {
    "scope": "fixed Qwen model metadata, PEFT/Transformers source and one research paper HTML; no weights/tokenizer model/runtime install",
    "model": {
        "repository": "Qwen/Qwen3-0.6B", "revision": REVISION,
        "weight_artifact": weights,
        "weight_downloaded": False, "weight_bytes_verified": False,
        "api_safetensors_inventory": api.get("safetensors"),
    },
    "files": files,
}
MANIFEST.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"files": len(files), "bytes": sum(r["bytes"] for r in files),
                  "revision": REVISION, "weights_downloaded": False}))
