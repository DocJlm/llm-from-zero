"""Freeze this delivery only, after verifying its immutable design/source inputs."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
READING=ROOT/"research/reading"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

design=READING/"adaptation-design-freeze.json"
manifest=json.loads(design.read_text(encoding="utf-8"))
for row in manifest["files"]+manifest["sources_verified"]:
    assert sha(ROOT/row["path"])==row["sha256"],row["path"]
paths=[p for p in (ROOT/"labs/53-low-rank-adaptation").rglob("*") if p.is_file() and "__pycache__" not in p.parts]
paths+=list((READING/"adaptation-drafts").glob("*.md"))
paths+=[p for p in READING.glob("adaptation-lab-*") if p.is_file() and p.name!="adaptation-lab-freeze.json"]
paths+=[p for p in (ROOT/"research").glob("adaptation-lab-*") if p.is_file()]
rows=[{"path":p.relative_to(ROOT).as_posix(),"bytes":p.stat().st_size,"sha256":sha(p)} for p in sorted(set(paths))]
out={"date":"2026-09-20","status":"author_frozen_root_review_and_site_acceptance_pending",
     "design_freeze_sha256":sha(design),"verified_design_files":len(manifest["files"]),
     "verified_source_files":len(manifest["sources_verified"]),"files":rows,
     "excluded":"This manifest itself; interpreter caches; previous frozen research bundles"}
target=READING/"adaptation-lab-freeze.json"
with target.open("x",encoding="utf-8",newline="\n") as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write("\n")
print(json.dumps({"files":len(rows),"manifest":target.relative_to(ROOT).as_posix(),"sha256":sha(target)},ensure_ascii=False,indent=2))
