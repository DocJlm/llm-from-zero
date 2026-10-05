"""Integrate private chapter 1509; retain independent/final/public gates."""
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


candidate = "research/reading/application-rag-course-candidate.md"
target = "docs/zh-cn/course/15-applications/retrieval-grounded-answers.md"
previous = "docs/zh-cn/course/15-applications/fusion-and-reranking.md"
accepted = json.loads((ROOT / "research/application-rag-source-acceptance.json").read_bytes())
assert accepted["chapter"] == record(candidate)
for key in ("author_review", "static", "lab_validation", "lab_tests", "tokenizer_validation", "hand"):
    assert accepted[key] == record(accepted[key]["path"])
raw = (ROOT / candidate).read_bytes()
pattern = rb"<!-- " + re.escape("维护状态：".encode("utf-8")) + rb".*?-->\r?\n\r?\n"
comments = re.findall(pattern, raw, re.S)
assert len(comments) == 1
formal = raw.replace(comments[0], b"", 1)
before = record(previous)
old = (ROOT / previous).read_bytes()
newline = b"\r\n" if b"\r\n" in old else b"\n"
marker = b"related:" + newline
assert old.count(marker) == 1 and b"  - course-retrieval-grounded-answers" not in old
readme = (ROOT / "README.md").read_bytes()
assert readme.count("219 篇内容页".encode("utf-8")) == 1
assert not (ROOT / target).exists() and not (ROOT / "research/application-rag-integration.json").exists()
write_new(target, formal)
(ROOT / previous).write_bytes(old.replace(marker, marker + b"  - course-retrieval-grounded-answers" + newline, 1))
(ROOT / "README.md").write_bytes(readme.replace("219 篇内容页".encode("utf-8"), "220 篇内容页".encode("utf-8"), 1))
result = {
    "date": datetime.now(timezone.utc).isoformat(),
    "status": "author_reviewed_integrated_pending_build_and_browser",
    "independent_review": "not_performed", "publication": "private_backup_only",
    "candidate_to_formal": "Only one maintenance comment and following blank line removed; all reader bytes preserved.",
    "sources": [record(n) for n in (candidate, target, previous,
                                   "research/reading/application-rag-course-author-review.md")],
    "previous_page_before": before,
    "previous_page_change": "One related ID; prior 1508 whole-file evidence predates this backlink.",
    "catalog_expected": {"articles": 220, "navigation": 7},
    "reader_story": "Search/navigation to 1509, read 27 formulas and six solutions, copy full F01 JSON, restore favorites/progress, links to/from 1508 and home.",
    "remaining": ["formal static", "production build", "bounded desktop/mobile browser", "independent/final review",
                  "remaining full book/reading/labs", "complete-edition public repository/Pages and online acceptance"],
}
write_new("research/application-rag-integration.json", (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"status": result["status"], "formal": record(target)}, ensure_ascii=False))
