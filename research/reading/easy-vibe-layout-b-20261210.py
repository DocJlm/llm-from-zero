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
    widgets=[(n,t) for n,t in full if re.match("<(?:WebTechTriad|CssBoxModel|CssFlexbox|DomManipulator) */>",t)]
    headings=[i for i,t in full if t.startswith("## ")]
    fences=[i for i,t in full if t.startswith(chr(96)*3)]
    assert len(headings)==8 and len(widgets)==4 and len(fences)==126 and len(full)==1211
    return dict(path=entry["path"],sha256=entry["sha256"],lines=len(lines),last=full[-1][0],
                nonempty=len(full),headings=headings,widgets=widgets,fences=fences),full


def verify():
    manifest=json.loads((HERE.parent/"manifests/datawhalechina--easy-vibe.json").read_bytes())
    entries={r["path"]:r for r in manifest["files"]}
    source=json.loads((HERE/"easy-vibe-root-36.jsonl").read_text("utf-8-sig").splitlines()[1])
    assert source["status"]=="full_text_read" and source["commit"]==manifest["commit"]
    original=entries[source["path"]]
    canonical,_=document(original)
    notes=[json.loads(s) for s in Path(__file__).with_suffix(".jsonl").read_text("utf8").splitlines()]
    first=HERE/"easy-vibe-layout-a-20261210.jsonl"
    assert len(notes)==7
    notes=[json.loads(s) for s in first.read_text("utf8").splitlines()]+notes
    assert len(notes)==9 and {r["path"] for r in notes}=={
        p for p in entries if p.endswith("/appendix/3-browser-and-frontend/html-css-layout.md") and p!=source["path"]}
    editions=[]
    lookup={}
    for i,row in enumerate(notes):
        entry=entries[row["path"]]
        lang=entry["path"].split("/")[1]
        assert row["canonical_path"]==source["path"] and row["canonical_blob_sha"]==original["blob_sha"]
        assert all(row[k]==manifest[k] for k in ["repository","commit"])
        assert all(row[k]==entry[k] for k in ["path","blob_sha","bytes"])
        doc,lines=document(entry)
        assert row["status"]=="duplicate" and row["type"]=="localized_translation"
        assert str(doc["last"])+" 行" in row["read_scope"]
        assert [t for _,t in doc["widgets"]]==[t for _,t in canonical["widgets"]]
        if i<2:
            assert lang==["en","zh-tw"][i]
            for j,(n,s) in enumerate(lines):
                lookup.setdefault(s,[]).append((lang,n,j))
            continue
        wrong,=[n for n,s in lines if "calculateTotal(" in s and "1005" in s]
        assert any("price * quantity" in s for _,s in lines)
        doc["incorrect_product_comment"]=wrong
        mapped={}
        for j,(n,s) in enumerate(lines):
            if s in lookup:
                ref,pos,_=min(lookup[s],key=lambda pair:abs(j-pair[2]))
                mapped[n]=f"{ref}:{pos}"
        assert len(mapped)==row["matched_nonempty_lines"]
        editions.append(dict(**doc,shared=mapped,read_separately=len(lines)-len(mapped)))
    # Use only independent fixtures, never evaluate snapshot text.
    expr="""const pairs=[undefined,null,0,"",false,"n"].map(v=>[String(v),
        v!==undefined?v:"default", v??"default"])
    console.log(JSON.stringify({pairs,product:"100"*5,sum:"100"+5}))"""
    examples=json.loads(subprocess.check_output(["node","-e",expr]))
    assert examples["product"]==500 and examples["sum"]=="1005"
    assert [r for r in examples["pairs"] if r[1]!=r[2]]==[["null",None,"default"]]
    codes=[]
    for name in ("selected","other"):
        result=subprocess.run(["node","--check","-"],input=f"const selected=1;const {name}=2;".encode(),capture_output=True)
        if name=="selected":
            assert b"already been declared" in result.stderr
        codes.append(result.returncode)
    assert codes[0]!=0 and codes[1]==0
    return dict(canonical=canonical,translations=editions,first_pair=first.with_suffix(".json").name,
                node=subprocess.check_output(["node","-v"],text=True).strip(),
                independent=examples,repeated_and_distinct_const_exit=codes,
                scope="前两份译文依原记录。其余七份的 shared 对齐已读英文或繁中去首尾空白后相同非空行，重复时取非空行次序最接近的一处。另写默认值、算术和同作用域声明样例。未执行上游代码或组件。")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("requires assertions")
    report=verify()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print([(d["path"].split("/")[1],d["read_separately"],len(d["shared"])) for d in report["translations"]])
