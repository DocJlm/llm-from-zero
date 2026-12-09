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
    widgets=[(n,t) for n,t in full if re.match("<(?:[A-Za-z]+Demo) */>",t)]
    headings=[i for i,t in full if t.startswith("## ")]
    fences=[i for i,t in full if t.startswith(chr(96)*3)]
    assert len(headings)==12 and len(widgets)==8 and len(fences)==52 and len(full)==768
    return dict(path=entry["path"],sha256=entry["sha256"],lines=len(lines),last=full[-1][0],
                nonempty=len(full),headings=headings,widgets=widgets,fences=fences),full


def verify():
    manifest=json.loads((HERE.parent/"manifests/datawhalechina--easy-vibe.json").read_bytes())
    entries={r["path"]:r for r in manifest["files"]}
    source=json.loads((HERE/"easy-vibe-root-36.jsonl").read_text("utf-8-sig").splitlines()[0])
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
        assert doc["lines"]==doc["last"]==1021
        assert doc["widgets"]==canonical["widgets"]
        shared=[n for n,t in lines if base.get(n)==t]
        assert len(shared)==row["matched_nonempty_lines"]
        base=dict(lines)
        assert "box-shadow 0.3s" in base[559] and "=> 10" in base[863] and "buffer = 5" in base[860]
        reports.append(dict(**doc,same_line_in_en=shared,read_separately=len(lines)-len(shared)))
    # Half-open intervals. Count all rows with positive intersection, even partly visible.
    examples=[]
    for screen,offset in ((500,5000),(860,5000),(860,5025),(860,5040),(860,5041)):
        shown=[n for n in range(240) if n*50<offset+screen and (n+1)*50>offset]
        start=max(0,offset//50-5)
        stop=min(240,start+10+2*5)
        examples.append(dict(viewport=screen,scroll=offset,visible=shown,selection=[start,stop],
                             missed=[n for n in shown if not start<=n<stop]))
    assert [ex["missed"] for ex in examples]==[[]]+[[115,116,117]]*3+[[115,116,117,118]]
    return dict(canonical=canonical,translations=reports,examples=examples,
                scope="独立整数算例，假设总共 240 条、每行 50 像素，selection 右端不含。只比较覆盖范围，未执行上游代码。")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("requires assertions")
    report=verify()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print([r["read_separately"] for r in report["translations"]],[x["missed"] for x in report["examples"]])
