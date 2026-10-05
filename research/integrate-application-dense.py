"""Promote the accepted 1507 reader text, retaining author-only review limits."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def record(name):
    raw = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def write_new(name, raw):
    with (ROOT / name).open("xb") as stream:
        stream.write(raw)


candidate = "research/reading/application-dense-course-candidate.md"
target = "docs/zh-cn/course/15-applications/retrieval-vectors.md"
accepted = json.loads((ROOT / "research/application-dense-source-acceptance.json").read_text(encoding="utf-8"))
assert accepted["chapter"] == record(candidate)
for key in ("author_review", "static", "lab_validation", "preparation_validation", "chapter_evidence"):
    assert record(accepted[key]["path"]) == accepted[key]
raw = (ROOT / candidate).read_bytes()
pattern = rb"<!-- " + re.escape("维护状态：".encode("utf-8")) + rb".*?-->\r?\n\r?\n"
comments = re.findall(pattern, raw, re.S)
assert len(comments) == 1
formal = raw.replace(comments[0], b"", 1)
previous = "docs/zh-cn/course/15-applications/lexical-retrieval.md"
before = record(previous)
old = (ROOT / previous).read_bytes()
newline = b"\r\n" if b"\r\n" in old else b"\n"
marker = b"related:" + newline
assert old.count(marker) == 1 and b"  - course-retrieval-vectors" not in old
readme_raw = (ROOT / "README.md").read_bytes()
old_count = "217 篇内容页".encode("utf-8")
assert readme_raw.count(old_count) == 1
checker = (ROOT / "research/check-application-dense-complete.mjs").read_text(encoding="utf-8")
for a, b in [
    ("const file='research/reading/application-dense-course-candidate.md';", "const file='docs/zh-cn/course/15-applications/retrieval-vectors.md';"),
    ("assert(!byId.has(data.id),'Candidate is not integrated by this check');", "assert.equal(byId.get(data.id)?.link,'/zh-cn/course/15-applications/retrieval-vectors');"),
    ("Complete candidate structure", "Formal 1507 structure"),
    ("No model rerun, independent review, integration, build or browser claim.", "No model rerun, independent review, build or browser claim."),
]:
    assert checker.count(a) == 1
    checker = checker.replace(a, b, 1)
write_new(target, formal)
write_new("research/check-application-dense-formal.mjs", checker.encode("utf-8"))
(ROOT / previous).write_bytes(old.replace(marker, marker + b"  - course-retrieval-vectors" + newline, 1))
(ROOT / "README.md").write_bytes(readme_raw.replace(old_count, "218 篇内容页".encode("utf-8"), 1))
result = {
    "date": datetime.now(timezone.utc).isoformat(),
    "status": "author_reviewed_integrated_pending_build_and_browser",
    "independent_review": "not_performed", "publication": "private_backup_only",
    "candidate_to_formal": "Removed only one maintenance comment and following blank line; preserved exact reader-facing bytes and evidence markers.",
    "sources": [record(p) for p in [candidate, target, previous, "research/reading/application-dense-course-author-review.md"]],
    "previous_page_before": before,
    "previous_page_change": "One related ID only; earlier 1506 whole-file identity predates this backlink.",
    "catalog_expected": {"articles": 218, "navigation": 7},
    "reader_story": "Find 1507 through search/navigation, read 35 equations and six disclosures, copy the complete saved main projection, move to/from 1506/home and restore favorite/progress.",
    "lab": "Existing core, fixtures and actual results unchanged; no model rerun. Preparation helper separately verified.",
    "remaining": ["formal static", "production build", "desktop/mobile bounded browser", "independent/final review", "all remaining book/reading/labs and final public repository/Pages acceptance"],
}
write_new("research/application-dense-integration.json", (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps(result, ensure_ascii=False, indent=2))
