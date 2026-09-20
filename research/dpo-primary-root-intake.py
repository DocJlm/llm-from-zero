"""Check the frozen research package; does not certify reading or run a model."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
freeze = ROOT / "research/reading/preference-primary-freeze.json"
digest = hashlib.sha256(freeze.read_bytes()).hexdigest()
assert digest == "f4d7f9c50139501b361445fda3aa8151c71348f4bed65daddfee38dda5a4251d"
data = json.loads(freeze.read_text(encoding="utf-8"))
for group in ("files", "source_files"):
    for item in data[group]:
        path = ROOT / item["path"]
        assert path.stat().st_size == item["bytes"], item["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"], item["path"]
print(json.dumps({"freeze_sha256": digest, "research_files": len(data["files"]),
                  "source_files": len(data["source_files"]), "all_identity_checks": True}))
