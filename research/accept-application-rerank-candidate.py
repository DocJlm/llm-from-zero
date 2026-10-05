"""Bind the author-read 1508 candidate to unchanged saved sources and CPU evidence."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))
def record(name):
    raw = (ROOT/name).read_bytes()
    return {"path":name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
verified = set()
def verify(value):
    if isinstance(value,list):
        for child in value: verify(child)
    elif isinstance(value,dict):
        if "path" in value and "sha256" in value:
            actual=record(value["path"])
            assert actual["sha256"]==value["sha256"],value["path"]
            if "bytes" in value: assert actual["bytes"]==value["bytes"]
            verified.add(value["path"])
        for child in value.values(): verify(child)

sources=["research/manifests/application-rerank-sources.json",
         "research/reading/application-rerank-source-ledger.json"]
for source in sources: verify(read(source))
static=read("research/application-rerank-complete-static-v1.json")
chapter=record(static["file"])
assert static["allPassed"] and static["sha256"]==chapter["sha256"] and static["bytes"]==chapter["bytes"]
assert static["sections"]==list(range(1,9)) and static["solutions"]==6
lab=read("research/application-rerank-lab-validation-v2.json")
assert lab["status"]=="saved_CPU_results_and_source_contracts_checked"
verify(lab["report"])
for update in lab["post_run_nonruntime_updates"]: verify(update["current"])
run=read("research/application-rerank-run-v1.json")
assert run["exit_code"]==0
verify(run["log"])
for source in run["sources"]:
    old=record("labs/90-fusion-reranking/results/reference-v1/inputs/lab90/"+Path(source["path"]).name)
    assert old["sha256"]==source["sha256"] and old["bytes"]==source["bytes"]
    if Path(source["path"]).name in ("retrieval.py","prepare_model.py"): verify(source)
assert not (ROOT/"docs/zh-cn/course/15-applications/fusion-and-reranking.md").exists()
accepted={"date":"2026-10-06","status":"complete_candidate_author_review_static_and_bounded_CPU_evidence_passed",
  "chapter":chapter,
  "author_review":record("research/reading/application-rerank-course-author-review.md"),
  "static":record("research/application-rerank-complete-static-v1.json"),
  "chapter_evidence":record("research/reading/application-rerank-chapter-evidence.json"),
  "source_records":[record(p) for p in sources],"identities_checked":len(verified),
  "lab_validation":record("research/application-rerank-lab-validation-v2.json"),
  "lab_author_review":record("research/reading/application-rerank-lab-author-review.md"),
  "lab_run":record("research/application-rerank-run-v1.json"),
  "lab_tests":record("research/application-rerank-tests-v1.json"),
  "test_repeatability_check":record("research/application-rerank-test-evidence-check.json"),
  "chapter_materialization":record("research/application-rerank-chapter-materialization.json"),
  "reading_scope":"Only pre-existing actual full/bounded reading records; no extra read claims from hash verification.",
  "independent_review":"not_performed","formal_integration":False,"build":False,"browser":False,"public_release":False,
  "remaining":["formal integration","production build","desktop/mobile bounded browser",
               "independent/final review and full remaining book requirements","public repository/Pages after full acceptance"]}
with (ROOT/"research/application-rerank-source-acceptance.json").open("x",encoding="utf-8",newline="\n") as f:
    json.dump(accepted,f,ensure_ascii=False,indent=2); f.write("\n")
print(json.dumps({"status":accepted["status"],"chapter":chapter,"identities_checked":len(verified)},ensure_ascii=False))
