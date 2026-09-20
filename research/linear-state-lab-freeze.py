"""Author delivery inventory; excludes its output to avoid circular hashes."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"research/reading/linear-state-lab-freeze.json"


def identify(path):
    return {"path":path.relative_to(ROOT).as_posix(),"bytes":path.stat().st_size,
            "sha256":hashlib.sha256(path.read_bytes()).hexdigest()}


files=list((ROOT/"labs/50-linear-state").rglob("*"))
files+=list((ROOT/"research/reading/linear-state-drafts").rglob("*"))
files+=list((ROOT/"research/reading").glob("linear-state-lab-*"))
files+=list((ROOT/"research").glob("linear-state-lab-*"))
files=sorted({p for p in files if p.is_file() and "__pycache__" not in p.parts and p!=OUT})
sources={}
records=[json.loads(line) for line in (ROOT/"research/reading/linear-state-lab-source-records.jsonl").read_text(encoding="utf-8").splitlines()]
for record in records:
    for field in ["source","text","image"]:
        item=record.get(field)
        if item:
            actual=identify(ROOT/item["path"])
            assert actual==item,(actual,item)
            sources[item["path"]]=actual
result={"date":"2026-09-20","author":"/root/read_foundations","state":"author_frozen_root_review_pending",
        "files":[identify(p) for p in files],"read_only_source_identities":list(sources.values()),
        "active_run":"labs/50-linear-state/runs/cpu-fixed-v2","archived_run":"labs/50-linear-state/runs/cpu-fixed-v1",
        "checks":{"behavior_groups":19,"finite_difference_coordinates":468,"python_prose_blocks":3,
                  "katex_display":32,"katex_inline":141,"exercise_answers_author_read":6,
                  "root_editorial_browser":"pending"},
        "limits":"No docs/build/shared config/old frozen packages changed. No model training, GPU, throughput or new complete-paper reading claim."}
with OUT.open("x",encoding="utf-8") as file:json.dump(result,file,ensure_ascii=False,indent=2);file.write("\n")
print(json.dumps({"file_count":len(files),"read_only_source_count":len(sources),"freeze":identify(OUT)},ensure_ascii=False,indent=2))
