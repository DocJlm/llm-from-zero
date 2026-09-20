"""Freeze the completed author draft, Lab55 sources/results and honest process records."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/"research/reading/dpo-lab-freeze.json"
paths=[]
for base in (ROOT/"labs/55-dpo",ROOT/"research/reading/dpo-drafts"):
    paths.extend(path for path in base.rglob("*") if path.is_file() and "__pycache__" not in path.parts and path.suffix!=".pyc")
for folder in ("research","research/reading"):
    paths.extend(path for path in (ROOT/folder).glob("dpo-lab-*") if path.is_file() and path!=DEST)
paths=sorted(set(paths))
records=[{"path":path.relative_to(ROOT).as_posix(),"bytes":path.stat().st_size,
          "sha256":hashlib.sha256(path.read_bytes()).hexdigest()} for path in paths]
formal=ROOT/"labs/55-dpo/outputs/cpu-formal-identity-v2/report.json"
report=json.loads(formal.read_text(encoding="utf-8"))
for name,expected in report["identity"]["sources"].items():
    assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected,name
content=json.loads((ROOT/"research/reading/dpo-lab-content-validation.json").read_text(encoding="utf-8"))
assert content["draft_sha256"]==hashlib.sha256((ROOT/"research/reading/dpo-drafts/direct-preference-optimization.md").read_bytes()).hexdigest()
dependencies=json.loads((ROOT/"labs/55-dpo/sources.json").read_text(encoding="utf-8"))["source_files"]
for row in dependencies:assert hashlib.sha256((ROOT/row["path"]).read_bytes()).hexdigest()==row["sha256"]
result={"date":"2026-09-20","status":"author_complete_frozen_pending_root_independent_review_and_site_acceptance",
        "files":records,"readonly_dependencies":dependencies,
        "formal_report":formal.relative_to(ROOT).as_posix(),"formal_report_sha256":hashlib.sha256(formal.read_bytes()).hexdigest(),
        "validation_scope":{"full_parameter_scalar_differences":840,"parameter_tensors":17,"logit_gradient_coordinates":640,
                            "behavior_groups":13,"python_body_blocks":3,"math_expressions":111,"answers_manually_reviewed":6},
        "history":"Old partial checkpoints, first complete report and exact source snapshots retained with failure notes; only identity-v2 is the current formal bundle.",
        "not_done":["root independent whole-file review","website build/navigation/search/mobile/browser acceptance","real task performance or external model training"]}
with DEST.open("x",encoding="utf-8",newline="\n") as handle:
    json.dump(result,handle,ensure_ascii=False,indent=2);handle.write("\n")
print(json.dumps({"files":len(records),"dependencies":len(dependencies),"manifest":DEST.relative_to(ROOT).as_posix(),
                  "sha256":hashlib.sha256(DEST.read_bytes()).hexdigest()}))
