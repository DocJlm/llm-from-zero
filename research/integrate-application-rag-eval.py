"""Accept author-reviewed 1510 for private integration; keep final gates open."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def record(path):
    raw = (ROOT / path).read_bytes()
    return {"path": path, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def save(path, obj):
    with (ROOT / path).open("xb") as f:
        f.write((json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


candidate = "research/reading/application-rag-eval-course-candidate.md"
target = "docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md"
previous = "docs/zh-cn/course/15-applications/retrieval-grounded-answers.md"
static_path = "research/application-rag-eval-static-v8.json"
static = json.loads((ROOT / static_path).read_bytes())
assert static["allPassed"] and static["sha256"] == record(candidate)["sha256"]
assert static["sections"] == list(range(1, 9)) and static["solutions"] == 6
manifest = json.loads((ROOT / "research/manifests/application-rag-eval-sources.json").read_bytes())
for spec in manifest["records"]:
    assert all(record(spec["path"])[k] == spec[k] for k in ["path", "bytes", "sha256"])
report_path = "labs/92-rag-evaluation/results/reference-v1/report.json"
report = json.loads((ROOT / report_path).read_bytes())
for spec in report["input_file_hashes"] + report["source_file_hashes"] + report["artifacts"] + [report["implementation"]]:
    assert record(spec["path"]) == spec
assert not report["model_execution"] and not report["automatic_judge"]
assert not (ROOT / target).exists()
acceptance_path = "research/application-rag-eval-source-acceptance.json"
integration_path = "research/application-rag-eval-integration.json"
assert not (ROOT / acceptance_path).exists() and not (ROOT / integration_path).exists()
acceptance = {
    "date": datetime.now(timezone.utc).isoformat(),
    "status": "author_reviewed_ready_for_private_integration",
    "chapter": record(candidate),
    "author_review": record("research/reading/application-rag-eval-course-author-review.md"),
    "static": record(static_path),
    "chapter_checks": record("research/application-rag-eval-chapter-checks.json"),
    "chapter_check_scope": "Python reader executed at full-draft revision; subsequent edits did not change code/data. Final static checks current body.",
    "lab_validation": record("research/application-rag-eval-lab-validation.json"),
    "lab_report": record(report_path),
    "lab_tests_current": record("labs/92-rag-evaluation/test_evaluate.py"),
    "hand": record("research/results/application-rag-eval-hand-v1.json"),
    "source_records": [record(p) for p in [
        "research/manifests/application-rag-eval-sources.json",
        "research/reading/application-rag-eval-source-ledger.json",
        "research/reading/application-rag-eval-primary-notes.md",
        "research/reading/application-rag-eval-teaching-notes.md"]],
    "source_identities_checked": [record(s["path"]) for s in manifest["records"]],
    "reading_scope": "Existing full/partial/reread records retained; byte checks are not new reading.",
    "independent_review": "not_performed", "public_release": False,
    "formal_integration": False, "build": False, "browser": False,
}
raw = (ROOT / candidate).read_bytes()
pattern = rb"<!-- " + re.escape("维护状态：".encode("utf-8")) + rb".*?-->\r?\n\r?\n"
comments = re.findall(pattern, raw, re.S)
assert len(comments) == 1
formal = raw.replace(comments[0], b"", 1)
old = (ROOT / previous).read_bytes()
before = record(previous)
newline = b"\r\n" if b"\r\n" in old else b"\n"
marker = b"related:" + newline
assert old.count(marker) == 1 and b"  - course-retrieval-answer-evaluation" not in old
readme = (ROOT / "README.md").read_bytes()
assert readme.count("220 篇内容页".encode("utf-8")) == 1
save(acceptance_path, acceptance)
with (ROOT / target).open("xb") as f:
    f.write(formal)
(ROOT / previous).write_bytes(old.replace(marker, marker + b"  - course-retrieval-answer-evaluation" + newline, 1))
(ROOT / "README.md").write_bytes(readme.replace("220 篇内容页".encode("utf-8"), "221 篇内容页".encode("utf-8"), 1))
integration = {
    "date": datetime.now(timezone.utc).isoformat(),
    "status": "author_reviewed_integrated_pending_build_and_browser",
    "independent_review": "not_performed", "publication": "private_backup_only",
    "candidate_to_formal": "Only maintenance comment plus following blank line removed; reader bytes unchanged.",
    "sources": [record(p) for p in [candidate, target, previous, "research/reading/application-rag-eval-course-author-review.md"]],
    "previous_page_before": before,
    "previous_page_change": "One related ID only; old 1509 whole-file acceptance predates backlink.",
    "catalog_expected": {"articles": 221, "navigation": 7},
    "reader_story": "Find chapter through title search/navigation; read formulas/tables and six solutions, copy Python reader, restore bookmark/progress, follow links to/from1509 and home.",
    "remaining": ["formal static", "production build", "bounded desktop/mobile browser",
                  "independent/final review", "remaining full book/reading/labs",
                  "complete-edition public repository/Pages and online acceptance"],
}
save(integration_path, integration)
print(json.dumps({"status": integration["status"], "formal": record(target)}, ensure_ascii=False))
