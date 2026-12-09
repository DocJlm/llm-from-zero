"""Trace each translated Markdown file to a fixed blob and map passages already read."""
from pathlib import Path
import hashlib
import json
import re
import subprocess


HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SNAPSHOT=ROOT/".references/datawhalechina/easy-vibe"


def document(entry):
    raw=(SNAPSHOT/entry["path"]).read_bytes()
    assert len(raw)==entry["bytes"] and hashlib.sha256(raw).hexdigest()==entry["sha256"]
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==entry["blob_sha"]
    lines=raw.decode("utf8").splitlines()
    full=[(i,t.strip()) for i,t in enumerate(lines,1) if t.strip()]
    widgets=[(n,t) for n,t in full if re.match("<(?:[A-Za-z]+Demo) */>",t)]
    headings=[i for i,t in full if t.startswith("## ")]
    fences=[i for i,t in full if t.startswith(chr(96)*3)]
    assert len(headings)==9 and len(widgets)==8 and len(fences)==40 and len(full)==668
    return dict(path=entry["path"],sha256=entry["sha256"],lines=len(lines),last=full[-1][0],
                nonempty=len(full),headings=headings,widgets=widgets,fences=fences),full


def verify():
    manifest=json.loads((HERE.parent/"manifests/datawhalechina--easy-vibe.json").read_bytes())
    entries={r["path"]:r for r in manifest["files"]}
    source=json.loads((HERE/"easy-vibe-root-34.jsonl").read_text("utf-8-sig").splitlines()[0])
    assert source["status"]=="full_text_read" and source["commit"]==manifest["commit"]
    original=entries[source["path"]]
    canonical,_=document(original)
    notes=[json.loads(s) for s in Path(__file__).with_suffix(".jsonl").read_text("utf8").splitlines()]
    assert [n["path"] for n in notes]==[source["path"].replace("/zh-cn/",f"/{lang}/") for lang in ("en","zh-tw")]
    base={}
    reports=[]
    for i,row in enumerate(notes):
        entry=entries[row["path"]]
        assert row["canonical_path"]==source["path"] and row["canonical_blob_sha"]==original["blob_sha"]
        assert all(row[k]==manifest[k] for k in ("repository","commit"))
        assert all(row[k]==entry[k] for k in ("path","blob_sha","bytes"))
        assert row["type"]=="localized_translation" and row["status"]=="duplicate"
        doc,lines=document(entry)
        assert doc["lines"]==doc["last"]==879
        assert doc["widgets"]==canonical["widgets"]
        shared=[n for n,t in lines if base.get(n)==t]
        assert len(shared)==row["matched_nonempty_lines"]
        base=dict(lines)
        assert "user?.name" in base[85] and "user && user.name" in base[85] and "[hash]" in base[853]
        reports.append(dict(**doc,same_line_in_en=shared,read_separately=len(lines)-len(shared)))
    # Use independent property and literal examples. No code comes from the snapshot.
    js="""const cases=[undefined,null,false,0,"",{size:3}]
    const show=x=>[typeof x,String(x)]
    console.log(JSON.stringify(cases.map(obj=>[show(obj),show(obj?.size),show(obj && obj.size)])))"""
    cases=json.loads(subprocess.check_output(["node","-e",js]))
    assert [a==b for _,a,b in cases]==[True,False,False,False,False,True]
    return dict(canonical=canonical,translations=reports,
                node=subprocess.check_output(["node","-v"],text=True).strip(),examples=cases,
                scope="同号非空行按去首尾空白后的整行比对。独立算例三列分别为输入、可选链和逻辑与，每项记录类型和字符串表示。没有执行上游片段或复测其性能。")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("requires assertions")
    report=verify()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print([r["read_separately"] for r in report["translations"]],report["examples"])
