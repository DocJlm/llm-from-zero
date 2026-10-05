"""Bind current chapter, recorded readings and actual experiment evidence."""
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]


def record(name):
    raw = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def read(name):
    return json.loads((ROOT / name).read_bytes())


def check(spec):
    actual = record(spec["path"])
    assert actual["bytes"] == spec["bytes"] and actual["sha256"] == spec["sha256"], spec["path"]
    return actual


source = read("research/manifests/application-rag-sources.json")
runtime = read("research/manifests/application-rag-runtime.json")
rows = source["records"] + runtime["sources"] + read("labs/91-grounded-answers/source-raw-inputs.json")["bindings"]
rows += [source["acquisition"], source["pdf_preparation"]]
checked = {row["path"]: check(row) for row in rows}
for row in read("research/application-rag-fixtures-freeze-v1.json")["files"]:
    check(row)
for row in read("research/application-rag-lab-code-freeze-v1.json")["files"]:
    check(row)
static = read("research/application-rag-static-v6.json")
chapter = record(static["file"])
assert chapter["bytes"] == static["bytes"] and chapter["sha256"] == static["sha256"]
assert static["allPassed"] and static["solutions"] == 6
lab = read("research/application-rag-lab-validation-v1.json")
check(lab["report"])
tests = read("research/application-rag-lab-tests-v1.json")
assert tests["successful"] and tests["tests_run"] == 7
for row in tests["files"]:
    check(row)
result = {
    "date": datetime.now(timezone.utc).isoformat(), "status": "author_reviewed_complete_candidate",
    "chapter": chapter,
    "author_review": record("research/reading/application-rag-course-author-review.md"),
    "static": record("research/application-rag-static-v6.json"),
    "source_records": [record(n) for n in ("research/manifests/application-rag-sources.json",
        "research/reading/application-rag-source-ledger.json", "research/manifests/application-rag-runtime.json")],
    "identities_checked": list(checked.values()),
    "hand": record("research/results/application-rag-hand-v1.json"),
    "tokenizer_validation": record("research/application-rag-tokenizer-validation.json"),
    "lab_validation": record("research/application-rag-lab-validation-v1.json"),
    "lab_author_review": record("research/reading/application-rag-lab-author-review.md"),
    "lab_tests": record("research/application-rag-lab-tests-v1.json"),
    "reading_scope": "Existing full/bounded reading records retained. Hash checks are not new full-text reads.",
    "independent_review": "not_performed", "formal_integration": False, "build": False,
    "browser": False, "public_release": False,
    "remaining": ["formal integration/static", "build", "bounded desktop/mobile browser",
                  "independent/final review", "remaining book/reading/labs", "complete-edition publication/online acceptance"],
}
with (ROOT / "research/application-rag-source-acceptance.json").open("xb") as stream:
    stream.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"status": result["status"], "identities_checked": len(checked), "chapter": chapter}, ensure_ascii=False))
