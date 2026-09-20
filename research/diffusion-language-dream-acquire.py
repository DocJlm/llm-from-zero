"""Acquire only public Dream text at a resolved fixed HF revision; never weights."""
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
MODEL = "Dream-org/Dream-v0-Instruct-7B"
REVISION = "05334cb9faaf763692dcf9d8737c642be2b2a6ae"
DEST = ROOT / ".references/diffusion-language/hf-dream" / REVISION
OUT = ROOT / "research/reading/diffusion-language-dream-hf-acquisition.json"
assert not OUT.exists()
DEST.mkdir(parents=True, exist_ok=False)
def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "llm-from-zero-source-review"})
    with urllib.request.urlopen(request, timeout=30) as response:
        raw = response.read(2000001)
        assert len(raw) <= 2000000
        return raw

metadata_url = f"https://huggingface.co/api/models/{MODEL}/revision/{REVISION}"
metadata_raw = fetch(metadata_url)
metadata = json.loads(metadata_raw)
assert metadata["id"] == MODEL and metadata["sha"] == REVISION
(DEST / "api-metadata.json").write_bytes(metadata_raw)
records = []
for name in ["README.md", "config.json", "generation_config.json", "generation_utils.py", "modeling_dream.py"]:
    url = f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}"
    raw = fetch(url)
    raw.decode("utf8")
    (DEST / name).write_bytes(raw)
    records.append({"file": name, "url": url, "path": (DEST / name).relative_to(ROOT).as_posix(),
                    "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "reading_status": "acquired_not_read"})
result = {"model": MODEL, "revision": REVISION, "official_link_evidence": "Fixed DreamLM/Dream README.md links this exact model at lines5-7 and uses it in the inference example.",
          "metadata_url": metadata_url, "metadata_sha256": hashlib.sha256(metadata_raw).hexdigest(),
          "files": records, "scope": "Public text only; no weights, tokenizers or remote-code execution; original acquisition manifest unchanged."}
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
print(json.dumps(result, ensure_ascii=False, indent=2))
