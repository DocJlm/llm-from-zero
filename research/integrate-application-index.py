"""Integrate the author-reviewed 1505 candidate, preserving reader-facing bytes."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def file_record(name):
    raw = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def write_new(name, raw):
    with (ROOT / name).open("xb") as stream:
        stream.write(raw)


def write_json(name, value):
    write_new(name, (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


candidate = "research/reading/application-index-course-candidate.md"
target = "docs/zh-cn/course/15-applications/traceable-index.md"
review = "research/reading/application-index-course-author-review.md"
check = json.loads((ROOT / "research/application-index-complete-static-v3.json").read_text(encoding="utf-8"))
assert check["allPassed"] and check["sha256"] == file_record(candidate)["sha256"]
raw = (ROOT / candidate).read_bytes()
pattern = rb"<!-- " + re.escape("制作状态：".encode("utf-8")) + rb".*?-->\r?\n\r?\n"
comments = re.findall(pattern, raw, re.S)
assert len(comments) == 1
formal = raw.replace(comments[0], b"", 1)
write_new(target, formal)
previous_name = "docs/zh-cn/course/15-applications/limited-tools.md"
previous = ROOT / previous_name
before = file_record(previous_name)
old = previous.read_bytes()
newline = b"\r\n" if b"\r\n" in old else b"\n"
marker = b"related:" + newline
assert old.count(marker) == 1 and b"  - course-traceable-index" not in old
previous.write_bytes(old.replace(marker, marker + b"  - course-traceable-index" + newline, 1))
readme = ROOT / "README.md"
readme_raw = readme.read_bytes()
count_marker = "215 篇内容页".encode("utf-8")
assert readme_raw.count(count_marker) == 1
readme.write_bytes(readme_raw.replace(count_marker, "216 篇内容页".encode("utf-8"), 1))
checker = (ROOT / "research/check-application-index-complete.mjs").read_text(encoding="utf-8")
replacements = [
    ("const file = 'research/reading/application-index-course-candidate.md';",
     "const file = 'docs/zh-cn/course/15-applications/traceable-index.md';"),
    ("assert(!catalog.has(data.id), 'Candidate not yet formally integrated');",
     "assert.equal(catalog.get(data.id)?.link, '/zh-cn/course/15-applications/traceable-index');"),
    ("Complete candidate static checks, literal contracts, selected actual Lab87 objects/count tables, and one read-only chapter source-roundtrip snippet. No new Lab run, editorial/independent review, integration, build or browser acceptance.",
     "Formal 1505 static checks, literal contracts, actual Lab87 objects/count tables and one read-only chapter snippet. Author review recorded separately; no independent review, build or browser acceptance implied."),
]
for old_text, new_text in replacements:
    assert checker.count(old_text) == 1
    checker = checker.replace(old_text, new_text, 1)
write_new("research/check-application-index-formal.mjs", checker.encode("utf-8"))
acceptance = {
    "status": "complete_candidate_author_review_and_bounded_evidence_accepted_for_formal_integration",
    "date": "2026-09-22", "review_type": "author_second_pass", "independent_review": "not_performed",
    "evidence": [file_record(name) for name in [
        candidate, review, "research/application-index-complete-static-v3.json",
        "research/application-index-lab-validation.json", "research/reading/application-index-chapter-evidence.json",
        "research/reading/application-index-source-notes.md", "research/reading/application-index-source-ledger.json",
        "research/manifests/application-index-sources.json"]],
    "upstream_reading": "Only the fixed, individually recorded source ranges; no new full-reading claim from this integration.",
    "lab": "Existing six-group result, formal reference-v1 and artifact checks inherited unchanged.",
    "remaining": ["independent/final review", "formal production build and browser acceptance", "remaining full book and public acceptance"],
}
write_json("research/application-index-source-acceptance.json", acceptance)
integration = {
    "status": "author_reviewed_integrated_pending_build_and_browser",
    "date": "2026-09-22", "review_type": "author_second_pass", "independent_review": "not_performed",
    "candidate_to_formal": "Exact bytes after removing only the one maintenance comment and following empty line; evidence markers retained.",
    "sources": [file_record(name) for name in [candidate, target, previous_name, review]],
    "previous_page_before": before, "previous_page_change": "related metadata only; original 1504 validation hash predates this link",
    "catalog_expected": {"articles": 216, "navigation": 7}, "publication": "private_backup_only",
    "lab": "No input/code edits or Lab87 rerun during chapter integration.",
    "remaining": ["formal static", "production build", "bounded browser", "independent/final review",
                  "rest of full book/reading and public online acceptance"],
}
write_json("research/application-index-integration.json", integration)
print(json.dumps(integration, ensure_ascii=False, indent=2))
