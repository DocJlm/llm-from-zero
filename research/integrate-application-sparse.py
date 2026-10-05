"""Promote 1506 with exact reader-facing bytes and preserve the previous page's body."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def record(name):
    raw=(ROOT/name).read_bytes()
    return {"path":name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}


def write_new(name, raw):
    with (ROOT/name).open("xb") as stream:
        stream.write(raw)


candidate="research/reading/application-sparse-course-candidate.md"
target="docs/zh-cn/course/15-applications/lexical-retrieval.md"
accepted=json.loads((ROOT/"research/application-sparse-source-acceptance.json").read_text(encoding="utf-8"))
assert accepted["chapter"] == record(candidate)
for item in [accepted["author_review"],accepted["static"],accepted["lab_validation"]]:
    assert record(item["path"]) == item
raw=(ROOT/candidate).read_bytes()
pattern=rb"<!-- "+re.escape("维护状态：".encode("utf-8"))+rb".*?-->\r?\n\r?\n"
comments=re.findall(pattern,raw,re.S)
assert len(comments)==1
formal=raw.replace(comments[0],b"",1)
write_new(target,formal)
previous="docs/zh-cn/course/15-applications/traceable-index.md"
before=record(previous)
old=(ROOT/previous).read_bytes()
newline=b"\r\n" if b"\r\n" in old else b"\n"
marker=b"related:"+newline
assert old.count(marker)==1 and b"  - course-lexical-retrieval" not in old
(ROOT/previous).write_bytes(old.replace(marker,marker+b"  - course-lexical-retrieval"+newline,1))
readme=ROOT/"README.md"
readme_raw=readme.read_bytes()
old_count="216 篇内容页".encode("utf-8")
assert readme_raw.count(old_count)==1
readme.write_bytes(readme_raw.replace(old_count,"217 篇内容页".encode("utf-8"),1))
checker=(ROOT/"research/check-application-sparse-complete.mjs").read_text(encoding="utf-8")
for a,b in [
    ("const file = 'research/reading/application-sparse-course-candidate.md';",
     "const file = 'docs/zh-cn/course/15-applications/lexical-retrieval.md';"),
    ("assert(!catalog.has(data.id), 'Complete candidate is not yet integrated');",
     "assert.equal(catalog.get(data.id)?.link, '/zh-cn/course/15-applications/lexical-retrieval');"),
    ("Complete candidate metadata/Markdown/math, six solutions, exact selected saved objects and tables, inherited unchanged counting snippet, one actual read-only saved-result snippet. No Lab rerun, independent review, site build or browser verification.",
     "Formal 1506 metadata/Markdown/math, six solutions, exact selected saved objects and tables, inherited unchanged counting snippet and read-only result snippet. No Lab rerun, independent review, site build or browser verification."),
]:
    assert checker.count(a)==1
    checker=checker.replace(a,b,1)
write_new("research/check-application-sparse-formal.mjs",checker.encode("utf-8"))
result={
    "date":"2026-10-05","status":"author_reviewed_integrated_pending_build_and_browser",
    "independent_review":"not_performed","publication":"private_backup_only",
    "candidate_to_formal":"Removed only one maintenance comment and following blank line; preserved exact reader-facing bytes and evidence markers.",
    "sources":[record(p) for p in [candidate,target,previous,"research/reading/application-sparse-course-author-review.md"]],
    "previous_page_before":before,"previous_page_change":"One related ID only; earlier 1505 whole-file identity predates this backlink.",
    "catalog_expected":{"articles":217,"navigation":7},
    "reader_story":"Find 1506 from search/navigation, read equations and six disclosures, copy the complete D1 record, move to/from 1505/home and restore favorite/progress.",
    "lab":"Existing code, fixtures and actual results unchanged; no Lab rerun.",
    "remaining":["formal static","production build","desktop/mobile bounded browser","independent/final review",
                 "all remaining book/reading/labs and final public repository/Pages acceptance"],
}
write_new("research/application-sparse-integration.json",(json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps(result,ensure_ascii=False,indent=2))
