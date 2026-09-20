"""Freeze the finite DPO proposal; this is not an experiment completion manifest."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
destination = ROOT / "research/reading/dpo-design-freeze.json"
files = []
for folder in ("research", "research/reading"):
    for path in (ROOT / folder).glob("dpo-design-*"):
        if path.is_file() and path != destination:
            files.append({"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size,
                          "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
data = {"date": "2026-09-20", "status": "author_design_frozen_pending_root_review_not_model_implementation",
        "files": sorted(files, key=lambda row: row["path"]),
        "model_run": False, "lab_directory_created": False,
        "static_result": "research/reading/dpo-design-static-checks.json"}
with destination.open("x", encoding="utf-8", newline="\n") as handle:
    json.dump(data, handle, ensure_ascii=False, indent=2)
    handle.write("\n")
print(json.dumps({"files": len(files), "manifest": destination.relative_to(ROOT).as_posix(),
                  "sha256": hashlib.sha256(destination.read_bytes()).hexdigest()}))
