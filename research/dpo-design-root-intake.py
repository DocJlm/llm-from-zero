"""Read-only identity intake for the approved Lab55 design, not an experiment."""
import hashlib
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
path = ROOT / "research/reading/dpo-design-freeze.json"
assert hashlib.sha256(path.read_bytes()).hexdigest() == "c4713de6f8e1cc7dff15dcb5f0b8f99e5df7e4c7b93234795ed5c1173cb24aee"
data = json.loads(path.read_text(encoding="utf-8"))
checks = json.loads((ROOT / "research/reading/dpo-design-static-checks.json").read_text(encoding="utf-8"))
for row in data["files"] + checks["source_identities"]:
    payload = (ROOT / row["path"]).read_bytes()
    assert len(payload) == row["bytes"] and hashlib.sha256(payload).hexdigest() == row["sha256"], row["path"]
print(json.dumps({"design_files_verified": len(data["files"]), "dependencies_verified": len(checks["source_identities"]),
                  "model_executed": False, "status": "identity_intake_passed"}))
