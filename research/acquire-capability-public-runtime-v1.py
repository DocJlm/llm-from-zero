"""Acquire tokenizer and source files, explicitly excluding pretrained weights."""
from pathlib import Path
from urllib.request import Request, urlopen
import datetime
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".references/capability-project-public-v1"
DEST = ROOT / "research/manifests/capability-project-public-runtime-v1.json"
OLD = ROOT / ".references/capability-project-v1"
REV = "c1899de289a04d12100db370d81485cdf75e47ca"
assert not OUT.exists() and not DEST.exists()
(OUT / "tokenizer").mkdir(parents=True)
files = []


def fetch(name, url, limit):
    with urlopen(Request(url, headers={"User-Agent": "llm-from-zero-primary-research/1.0"}), timeout=45) as response:
        raw = response.read(limit+1)
        assert len(raw) <= limit
        final_url = response.url
    path = OUT / name
    path.write_bytes(raw)
    files.append({"path": path.relative_to(ROOT).as_posix(), "url": url, "final_url": final_url,
                  "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                  "acquired_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  "reading_status": "acquired_not_read"})
    return raw


tokenizer = fetch("tokenizer/tokenizer.json",
    f"https://huggingface.co/Qwen/Qwen3-0.6B/resolve/{REV}/tokenizer.json", 12_000_000)
assert len(tokenizer) == 11422654
assert hashlib.sha256(tokenizer).hexdigest() == "aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4"
for name in ["config.json", "tokenizer_config.json", "generation_config.json"]:
    raw = (OLD / ("qwen-"+name)).read_bytes()
    (OUT / "tokenizer" / name).write_bytes(raw)
    files.append({"path": (OUT / "tokenizer" / name).relative_to(ROOT).as_posix(),
                  "url": f"https://huggingface.co/Qwen/Qwen3-0.6B/resolve/{REV}/{name}",
                  "copied_from": (OLD / ("qwen-"+name)).relative_to(ROOT).as_posix(),
                  "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                  "reading_status": "prior_fixed_metadata_copy"})
for local, remote in [
    ("modeling_qwen3.py", "src/transformers/models/qwen3/modeling_qwen3.py"),
    ("tokenization_utils_base.py", "src/transformers/tokenization_utils_base.py"),
    ("chat_template_utils.py", "src/transformers/utils/chat_template_utils.py"),
    ("chat_templating.md", "docs/source/en/chat_templating.md"),
]:
    fetch(local, "https://raw.githubusercontent.com/huggingface/transformers/v4.57.3/"+remote, 1_000_000)
record = {"model_revision": REV, "transformers_source_tag": "v4.57.3",
          "tokenizer_bytes_verified": True, "model_weights_downloaded": False,
          "scope": "tokenizer/metadata and relevant runtime sources only", "files": files}
DEST.write_bytes((json.dumps(record, ensure_ascii=False, indent=2)+"\n").encode())
print(json.dumps({"files": len(files), "bytes": sum(f["bytes"] for f in files),
                  "tokenizer_bytes_verified": True, "weights_downloaded": False}))
