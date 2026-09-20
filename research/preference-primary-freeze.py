"""Freeze only this agent's completed DPO research deliverables, excluding self-reference."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
manifest_path = ROOT / "research/reading/preference-primary-freeze.json"
paths = []
for folder in ("research", "research/reading", "research/manifests"):
    paths.extend(p for p in (ROOT / folder).glob("preference-primary-*") if p.is_file() and p != manifest_path)
records = [{"path": p.relative_to(ROOT).as_posix(), "bytes": p.stat().st_size,
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(paths)]
paper = json.loads((ROOT / "research/manifests/preference-primary-dpo-v3.json").read_text(encoding="utf-8"))
code = json.loads((ROOT / "research/manifests/preference-primary-code.json").read_text(encoding="utf-8"))
sources = [paper["pdf"], paper["abstract"]]
for page in paper["pages"]:
    sources.extend([page["text"], page["image"]])
sources.extend(code["files"])
for row in sources:
    assert hashlib.sha256((ROOT / row["path"]).read_bytes()).hexdigest() == row["sha256"]
result = {"date": "2026-09-20", "status": "author_research_frozen_pending_root_independent_review",
          "files": records, "source_files": sources, "source_scope": "69 acquired source objects; 27 full paper text pages, 22 visual pages, 13 selected repository files read; no claim of 69 tutorials or whole-repo reading",
          "new_task_boundary": "Only subsequent research/dpo-design-* and research/reading/dpo-design-* may change; no Lab55 implementation authorized yet."}
with manifest_path.open("x", encoding="utf-8", newline="\n") as handle:
    json.dump(result, handle, ensure_ascii=False, indent=2)
    handle.write("\n")
print(json.dumps({"manifest": manifest_path.relative_to(ROOT).as_posix(), "files": len(records),
                  "sources": len(sources), "sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest()}))
