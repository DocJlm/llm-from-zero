"""Bind the complete author-reviewed candidate to existing sources and actual lab evidence."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(relative):
    return json.loads((ROOT/relative).read_text(encoding="utf-8"))


def identity(relative):
    raw = (ROOT/relative).read_bytes()
    return {"path":relative,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}


verified = set()


def verify_records(value):
    if isinstance(value, list):
        for item in value:
            verify_records(item)
    elif isinstance(value, dict):
        if "path" in value and "sha256" in value:
            actual = identity(value["path"])
            assert actual["sha256"] == value["sha256"], value["path"]
            if "bytes" in value:
                assert actual["bytes"] == value["bytes"], value["path"]
            verified.add(value["path"])
        for item in value.values():
            verify_records(item)


source_files = [
    "research/reading/application-sparse-source-ledger.json",
    "research/reading/application-sparse-iir-basics-ledger.json",
    "research/manifests/application-sparse-sources.json",
    "research/manifests/application-sparse-iir-basics.json",
]
for name in source_files:
    verify_records(read(name))
static = read("research/application-sparse-complete-static-v2.json")
assert static["allPassed"]
candidate = identity(static["file"])
assert candidate["bytes"] == static["bytes"] and candidate["sha256"] == static["sha256"]
lab = read("research/application-sparse-lab-validation.json")
assert lab["all_passed"]
verify_records(lab)
assert not (ROOT/"docs/zh-cn/course/15-applications/lexical-retrieval.md").exists()
result = {
    "date":"2026-10-05","status":"complete_candidate_author_review_static_and_bounded_lab_passed",
    "chapter":candidate,"author_review":identity("research/reading/application-sparse-course-author-review.md"),
    "static":identity("research/application-sparse-complete-static-v2.json"),
    "chapter_evidence":identity("research/reading/application-sparse-chapter-evidence.json"),
    "source_records":[identity(name) for name in source_files],
    "source_notes":identity("research/reading/application-sparse-source-notes.md"),
    "lab_validation":identity("research/application-sparse-lab-validation.json"),
    "lab_author_review":identity("research/reading/application-sparse-lab-author-review.md"),
    "identity_files_verified":len(verified),
    "reading_scope":"Inherited explicitly bounded source records; this check verifies bytes, not new reading. PRF/IIR remain selected-page reading, not full papers/books.",
    "new_work":"Sections 4-8 and six complete solutions, author reread/repairs, saved-object/table consistency and a read-only result snippet.",
    "independent_review":"not_performed",
    "formal_integration":False,"build":False,"browser":False,"public_release":False,
    "remaining":["formal integration and previous-chapter related link","production build and desktop/mobile browser checks",
                 "independent review and all remaining full-book requirements","complete-edition public repository and Pages after acceptance"],
}
target=ROOT/"research/application-sparse-source-acceptance.json"
with target.open("xb") as stream:
    stream.write((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps({"status":result["status"],"candidate":candidate,"identity_files_verified":len(verified)},ensure_ascii=False))
