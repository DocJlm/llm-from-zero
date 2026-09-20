"""Acquire only explicitly selected official GPT source/config files, no weights."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SOURCES = [
    ("finetune-transformer-lm", "a69b5c43b0452462890bca8ff92fb75dee9290cf",
     ["README.md", "LICENSE", "analysis.py", "datasets.py", "opt.py", "text_utils.py", "train.py", "utils.py",
      "model/encoder_bpe_40000.json", "model/vocab_40000.bpe", "model/params_shapes.json"]),
    ("gpt-2", "9b63575ef42771a015060c964af2c3da4cf7c8ab",
     ["README.md", "LICENSE", "model_card.md", "requirements.txt", "DEVELOPERS.md", "download_model.py",
      "src/encoder.py", "src/model.py", "src/sample.py", "src/interactive_conditional_samples.py", "src/generate_unconditional_samples.py"]),
]

def acquire(item):
    repo, commit, name = item
    url = f"https://raw.githubusercontent.com/openai/{repo}/{commit}/{name}"
    path = ROOT / ".references/openai" / repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        request = urllib.request.Request(url, headers={"User-Agent": "llm-from-zero-research"})
        with urllib.request.urlopen(request, timeout=60) as response:
            data = response.read()
        path.write_bytes(data)
    data = path.read_bytes()
    return {"repository": f"openai/{repo}", "commit": commit, "path": name, "url": url,
            "cache": path.relative_to(ROOT).as_posix(), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "status": "acquired_not_read"}

items = [(repo, commit, name) for repo, commit, names in SOURCES for name in names]
with ThreadPoolExecutor(max_workers=4) as pool:
    records = list(pool.map(acquire, items))
destination = ROOT / "research/manifests/gpt-original-code.json"
if not destination.exists():
    destination.write_text(json.dumps({"acquired_at": datetime.now(timezone.utc).isoformat(), "files": records,
                                      "scope": "Selected text source and tokenizer metadata; no weights or training data"},
                                     ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
print(json.dumps({"files": len(records), "bytes": sum(r["bytes"] for r in records), "manifest": str(destination)}))
