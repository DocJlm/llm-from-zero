"""Trace each translated Markdown file to a fixed blob and map passages already read."""
from pathlib import Path
import hashlib
import json
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SNAPSHOT=ROOT/".references/datawhalechina/easy-vibe"


def document(entry):
    raw=(SNAPSHOT/entry["path"]).read_bytes()
    assert len(raw)==entry["bytes"] and hashlib.sha256(raw).hexdigest()==entry["sha256"]
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==entry["blob_sha"]
    lines=raw.decode("utf8").splitlines()
    full=[(i,t.strip()) for i,t in enumerate(lines,1) if t.strip()]
    widgets=[(n,t) for n,t in full if re.match("<Git[A-Za-z]+ */>",t)]
    headings=[i for i,t in full if t.startswith("## ")]
    fences=[i for i,t in full if t.startswith(chr(96)*3)]
    assert len(headings)==11 and len(widgets)==4 and len(fences)==48
    return dict(path=entry["path"],sha256=entry["sha256"],lines=len(lines),last=full[-1][0],
                nonempty=len(full),headings=headings,widgets=widgets,fences=fences),full


def verify():
    manifest=json.loads((HERE.parent/"manifests/datawhalechina--easy-vibe.json").read_bytes())
    entries={r["path"]:r for r in manifest["files"]}
    source=json.loads((HERE/"easy-vibe-root-06.jsonl").read_text("utf-8-sig").splitlines()[2])
    assert source["status"]=="full_text_read" and source["commit"]==manifest["commit"]
    original=entries[source["path"]]
    canonical,_=document(original)
    notes=[json.loads(s) for s in Path(__file__).with_suffix(".jsonl").read_text("utf8").splitlines()]
    assert len(notes)==9 and {r["path"] for r in notes}=={
        p for p in entries if p.endswith("/appendix/2-development-tools/git-version-control.md") and p!=source["path"]}
    editions=[]
    lookup={}
    for i,row in enumerate(notes):
        entry=entries[row["path"]]
        lang=entry["path"].split("/")[1]
        assert row["canonical_path"]==source["path"] and row["canonical_blob_sha"]==original["blob_sha"]
        assert all(row[k]==manifest[k] for k in ["repository","commit"])
        assert all(row[k]==entry[k] for k in ["path","blob_sha","bytes"])
        doc,lines=document(entry)
        assert str(doc["last"])+" 行" in row["read_scope"]
        assert [t for _,t in doc["widgets"]]==[t for _,t in canonical["widgets"]]
        mapped={}
        for j,(n,s) in enumerate(lines):
            if s in lookup:
                ref,pos,_=min(lookup[s],key=lambda pair:abs(j-pair[2]))
                mapped[n]=f"{ref}:{pos}"
        assert len(mapped)==row["matched_nonempty_lines"]
        if i<2:
            assert lang==["en","zh-tw"][i]
            for j,(n,s) in enumerate(lines):
                lookup.setdefault(s,[]).append((lang,n,j))
        editions.append(dict(**doc,shared=mapped,read_separately=len(lines)-len(mapped)))
    return dict(canonical=canonical,translations=editions,
                git_sources=["https://git-scm.com/docs/git-"+slug for slug in ("status","diff","restore","switch","push","pull")]+
                            ["https://git-scm.com/docs/gitrevisions"],
                local_evidence="research/first-edition-review/part02-git.json",
                scope="只核短状态、差异来源、索引路径、撤回暂存、切换与本地编辑、上游跟踪和拉取方式的相关说明。未运行上游组件或远程协作流程。shared 对齐去首尾空白后相同的非空行。")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("requires assertions")
    report=verify()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print([(d["path"].split("/")[1],d["read_separately"],len(d["shared"])) for d in report["translations"]])
