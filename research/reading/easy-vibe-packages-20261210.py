"""Trace each translated Markdown file to a fixed blob and map passages already read."""
from pathlib import Path
import hashlib
import json
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SNAPSHOT=ROOT/".references/datawhalechina/easy-vibe"


def document(entry, packages):
    raw=(SNAPSHOT/entry["path"]).read_bytes()
    assert len(raw)==entry["bytes"] and hashlib.sha256(raw).hexdigest()==entry["sha256"]
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==entry["blob_sha"]
    lines=raw.decode("utf8").splitlines()
    full=[(i,t.strip()) for i,t in enumerate(lines,1) if t.strip()]
    widgets=[(n,t) for n,t in full if re.fullmatch(r"<[A-Za-z]+ */>",t)]
    headings=[i for i,t in full if t.startswith("## ")]
    fences=[i for i,t in full if t.startswith(chr(96)*3)]
    quoted_fences=[i for i,t in full if t.startswith("> "+chr(96)*3)]
    assert (len(headings),len(widgets),len(fences),len(quoted_fences))==((10,3,22,2) if packages else (8,6,16,0))
    return dict(path=entry["path"],sha256=entry["sha256"],lines=len(lines),last=full[-1][0],
                nonempty=len(full),headings=headings,widgets=widgets,fences=fences,quoted_fences=quoted_fences),full


def verify(packages):
    manifest=json.loads((HERE.parent/"manifests/datawhalechina--easy-vibe.json").read_bytes())
    entries={r["path"]:r for r in manifest["files"]}
    part,line,slug=("04",8,"package-managers") if packages else ("07",1,"ports-localhost")
    source=json.loads((HERE/f"easy-vibe-root-{part}.jsonl").read_text("utf-8-sig").splitlines()[line-1])
    assert source["status"]=="full_text_read" and source["commit"]==manifest["commit"]
    original=entries[source["path"]]
    canonical,_=document(original,packages)
    prefix="easy-vibe-"+("packages" if packages else "ports")+"-20261210"
    notes=[json.loads(s) for s in (HERE/(prefix+".jsonl")).read_text("utf8").splitlines()]
    if not packages:
        prior=(HERE/"easy-vibe-localhost-resolution-20261209.jsonl").read_text("utf8").splitlines()
        notes=[json.loads(s) for s in prior[:2]]+notes
    assert len(notes)==9 and {r["path"] for r in notes}=={
        p for p in entries if p.endswith(f"/appendix/2-development-tools/{slug}.md") and p!=source["path"]}
    editions=[]
    lookup={}
    for i,row in enumerate(notes):
        entry=entries[row["path"]]
        lang=entry["path"].split("/")[1]
        assert row["canonical_path"]==source["path"] and row["canonical_blob_sha"]==original["blob_sha"]
        assert all(row[k]==manifest[k] for k in ["repository","commit"])
        assert all(row[k]==entry[k] for k in ["path","blob_sha","bytes"])
        doc,lines=document(entry,packages)
        assert row["status"]=="duplicate" and row["type"]=="localized_translation"
        assert row["canonical_reading"]==f"research/reading/easy-vibe-root-{part}.jsonl#L{line}"
        if packages or i>=2:
            assert str(doc["last"])+" 行" in row["read_scope"]
        assert [t for _,t in doc["widgets"]]==[t for _,t in canonical["widgets"]]
        mapped={}
        for j,(n,s) in enumerate(lines):
            if s in lookup:
                ref,pos,_=min(lookup[s],key=lambda pair:abs(j-pair[2]))
                mapped[n]=f"{ref}:{pos}"
        if packages or i>=2:
            assert len(mapped)==row["matched_nonempty_lines"]
            assert row["verification"]=="research/reading/"+prefix+".json"
        if i<2:
            assert lang==["en","zh-tw"][i]
            for j,(n,s) in enumerate(lines):
                lookup.setdefault(s,[]).append((lang,n,j))
        editions.append(dict(**doc,shared=mapped,read_separately=len(lines)-len(mapped)))
    evidence="part02-packages.json" if packages else "part13-service-3.12.4.json"
    return prefix,dict(canonical=canonical,translations=editions,first_new_row=0 if packages else 2,
                       local_evidence="research/first-edition-review/"+evidence,
                       scope="shared 映射去行首尾空白后完全相同的非空行，取非空行序号最接近的已读行。端口前两篇沿用 12 月 9 日记录，仅作为对照，不计新增。组件和命令仅阅读。")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("requires assertions")
    for packages in (True,False):
        prefix,report=verify(packages)
        (HERE/(prefix+".json")).write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
        print(prefix,[(d["path"].split("/")[1],d["read_separately"],len(d["shared"])) for d in report["translations"]])
