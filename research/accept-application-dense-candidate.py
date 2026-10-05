"""Bind the complete author-reviewed chapter to sources and its unchanged CPU results."""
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
        for item in value:
            verify(item)
    elif isinstance(value,dict):
        if "path" in value and "sha256" in value:
            actual = record(value["path"])
            assert actual["sha256"]==value["sha256"],value["path"]
            if "bytes" in value:
                assert actual["bytes"]==value["bytes"],value["path"]
            verified.add(value["path"])
        for item in value.values():
            verify(item)


sources = ["research/manifests/application-dense-sources.json",
           "research/reading/application-dense-source-ledger.json",
           "research/manifests/application-dense-runtime.json",
           "research/manifests/application-dense-faiss-indexing.json"]
for name in sources:
    verify(read(name))
static = read("research/application-dense-complete-static-v3.json")
chapter = record(static["file"])
assert static["allPassed"] and chapter["bytes"]==static["bytes"] and chapter["sha256"]==static["sha256"]
lab = read("research/application-dense-lab-validation.json")
assert lab["status"]=="saved_artifacts_verified_without_model_rerun"
tests = read("research/application-dense-tests-v1.json")
assert tests["status"]=="passed"
verify(tests["files"])
run = read("research/application-dense-run-v1.json")
assert run["returncode"]==0 and run["status"]=="completed"
base = "labs/89-retrieval-vectors/results/reference-v1/"
for item in run["sources"]:
    old = record(base+"inputs/"+Path(item["path"]).name)
    assert old["sha256"]==item["sha256"] and old["bytes"]==item["bytes"]
    if item["path"].endswith(".py"):
        assert record(item["path"])==item
report = read(base+"report.json")
for row in report["artifacts"]:
    actual = record(base+row["path"])
    assert actual["sha256"]==row["sha256"] and actual["bytes"]==row["bytes"]
preparation = read("research/application-dense-model-preparation-validation.json")
assert preparation["status"]=="preparation_checks_passed"
assert record("labs/89-retrieval-vectors/prepare_model.py")["sha256"]==preparation["helper_sha256"]
assert record("labs/89-retrieval-vectors/README.md")["sha256"]==preparation["README_sha256"]
assert not (ROOT/"docs/zh-cn/course/15-applications/retrieval-vectors.md").exists()
accepted = {
    "date":"2026-10-06","status":"complete_candidate_author_review_static_and_bounded_CPU_lab_passed",
    "chapter":chapter,"author_review":record("research/reading/application-dense-course-author-review.md"),
    "static":record("research/application-dense-complete-static-v3.json"),
    "chapter_evidence":record("research/reading/application-dense-chapter-evidence.json"),
    "source_records":[record(name) for name in sources],
    "lab_validation":record("research/application-dense-lab-validation.json"),
    "lab_author_review":record("research/reading/application-dense-lab-author-review.md"),
    "lab_run":record("research/application-dense-run-v1.json"),"lab_tests":record("research/application-dense-tests-v1.json"),
    "preparation_validation":record("research/application-dense-model-preparation-validation.json"),
    "current_README":record("labs/89-retrieval-vectors/README.md"),
    "README_delta":"Original run copy retained; current instructions add verified six-file preparation. Runtime/test .py unchanged.",
    "identity_sources_verified":len(verified),"lab_nonreport_artifacts_verified":len(report["artifacts"]),
    "reading_scope":"Only recorded actual full/bounded source reading; no new read status inferred from these hash checks.",
    "independent_review":"not_performed","formal_integration":False,"build":False,"browser":False,"public_release":False,
    "remaining":["formal integration","production build","desktop/mobile bounded browser",
                 "independent/final review and all remaining book requirements","public repository/Pages only after complete-edition acceptance"]
}
path = ROOT/"research/application-dense-source-acceptance.json"
with path.open("xb") as stream:
    stream.write((json.dumps(accepted,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps({"status":accepted["status"],"chapter":chapter,"sources_verified":len(verified),
                  "lab_artifacts_verified":len(report["artifacts"])},ensure_ascii=False))
