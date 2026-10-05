"""Promote the author-reviewed 1508 text while preserving remaining acceptance gates."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
def record(name):
    raw=(ROOT/name).read_bytes()
    return {"path":name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def write_new(name,raw):
    with (ROOT/name).open("xb") as f: f.write(raw)
candidate="research/reading/application-rerank-course-candidate.md"
target="docs/zh-cn/course/15-applications/fusion-and-reranking.md"
accepted=json.loads((ROOT/"research/application-rerank-source-acceptance.json").read_text(encoding="utf-8"))
assert accepted["chapter"]==record(candidate)
for key in ("author_review","static","lab_validation","chapter_evidence"):
    assert record(accepted[key]["path"])==accepted[key]
raw=(ROOT/candidate).read_bytes()
pattern=rb"<!-- "+re.escape("维护状态：".encode("utf-8"))+rb".*?-->\r?\n\r?\n"
comments=re.findall(pattern,raw,re.S)
assert len(comments)==1
formal=raw.replace(comments[0],b"",1)
previous="docs/zh-cn/course/15-applications/retrieval-vectors.md"
before=record(previous)
old=(ROOT/previous).read_bytes()
newline=b"\r\n" if b"\r\n" in old else b"\n"
marker=b"related:"+newline
assert old.count(marker)==1 and b"  - course-fusion-and-reranking" not in old
readme=(ROOT/"README.md").read_bytes()
assert readme.count("218 篇内容页".encode("utf-8"))==1
write_new(target,formal)
(ROOT/previous).write_bytes(old.replace(marker,marker+b"  - course-fusion-and-reranking"+newline,1))
(ROOT/"README.md").write_bytes(readme.replace("218 篇内容页".encode("utf-8"),"219 篇内容页".encode("utf-8"),1))
result={"date":datetime.now(timezone.utc).isoformat(),"status":"author_reviewed_integrated_pending_build_and_browser",
 "independent_review":"not_performed","publication":"private_backup_only",
 "candidate_to_formal":"Only one maintenance comment and its following blank line removed; reader bytes preserved.",
 "sources":[record(p) for p in (candidate,target,previous,"research/reading/application-rerank-course-author-review.md")],
 "previous_page_before":before,"previous_page_change":"One related ID; prior 1507 whole-file evidence predates this backlink.",
 "catalog_expected":{"articles":219,"navigation":7},
 "reader_story":"Search/navigation to 1508, read formulas and six solutions, copy complete saved main projection, restore favorite/progress and use links to/from 1507 and home.",
 "remaining":["formal static","production build","desktop/mobile bounded browser","independent/final review",
              "full book/reading/lab scope and final public repository/Pages acceptance"]}
write_new("research/application-rerank-integration.json",(json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps(result,ensure_ascii=False,indent=2))
