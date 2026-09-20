"""Read official release metadata only; never fetch checkpoints."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request

root = Path(__file__).resolve().parents[1]
items = [(name, "hparams.json") for name in ["124M", "355M", "774M", "1558M"]]
items += [("124M", name) for name in ["encoder.json", "vocab.bpe"]]
records = []
for model, filename in items:
    url = f"https://openaipublic.blob.core.windows.net/gpt-2/models/{model}/{filename}"
    destination = root / ".references/openai/gpt-2/models" / model / filename
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        request = urllib.request.Request(url, headers={"User-Agent": "llm-from-zero-research"})
        with urllib.request.urlopen(request, timeout=45) as response:
            destination.write_bytes(response.read())
    data = destination.read_bytes()
    records.append({"model": model, "file": filename, "url": url,
                    "cache": destination.relative_to(root).as_posix(), "bytes": len(data),
                    "sha256": hashlib.sha256(data).hexdigest(), "status": "acquired_not_read"})
manifest = root / "research/manifests/gpt2-release-metadata.json"
if not manifest.exists():
    manifest.write_text(json.dumps({"acquired_at": datetime.now(timezone.utc).isoformat(), "files": records,
                                   "url_provenance": "Pinned official download_model.py plus DEVELOPERS.md model names",
                                   "scope": "Configuration and tokenizer, no weights"}, indent=2)+"\n", encoding="utf-8")
print(json.dumps({"files": len(records), "bytes": sum(r["bytes"] for r in records)}))
