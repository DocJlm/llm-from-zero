"""Pin small MiMo source/configuration files. Never download weights or execute source."""
import hashlib
import json
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
MODELS = ["MiMo-7B-Base", "MiMo-7B-SFT", "MiMo-7B-RL-Zero", "MiMo-7B-RL", "MiMo-7B-RL-0530"]
FILES = ["README.md", "config.json", "generation_config.json", "tokenizer_config.json",
         "configuration_mimo.py", "modeling_mimo.py", "model.safetensors.index.json"]

def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "llm-from-zero source study"}), timeout=45) as response:
        data = response.read(2_000_001)
    if len(data) > 2_000_000:
        raise ValueError("refuse unexpectedly large metadata file")
    return data

manifest = ROOT / "research/manifests/huggingface--mimo-7b.json"
if manifest.exists():
    raise FileExistsError("keep the existing source snapshot; use a separately named later survey")
rows = []
for model in MODELS:
    repository = f"XiaomiMiMo/{model}"
    metadata = json.loads(fetch(f"https://huggingface.co/api/models/{repository}"))
    commit = metadata["sha"]
    available = {item["rfilename"] for item in metadata["siblings"]}
    destination = ROOT / ".references/huggingface/XiaomiMiMo" / model / commit
    destination.mkdir(parents=True, exist_ok=True)
    row = {"repository": repository, "commit": commit, "files": []}
    for name in FILES:
        if name not in available:
            row["files"].append({"path": name, "state": "not_present_at_commit"})
            continue
        url = f"https://huggingface.co/{repository}/resolve/{commit}/{quote(name)}"
        data = fetch(url)
        path = destination / name
        path.write_bytes(data)
        row["files"].append({"path": name, "url": url, "cache_path": path.relative_to(ROOT).as_posix(),
                             "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                             "state": "acquired_unread"})
    rows.append(row)
    print(json.dumps({"repository": repository, "commit": commit,
                      "files_acquired": sum(x["state"] == "acquired_unread" for x in row["files"])}, ensure_ascii=False), flush=True)
manifest.write_text(json.dumps({"date": "2026-09-19", "scope": "small text and index only; no weights", "models": rows},
                               ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
