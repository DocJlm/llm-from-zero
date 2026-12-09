"""Verify edition identity and document-order mappings, independently of reading credit."""
from hashlib import sha1,sha256
from pathlib import Path
import json
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NOTE=Path(__file__).with_suffix(".jsonl")
ORIGINAL=HERE/"easy-vibe-root-18.jsonl"
SUFFIX="/appendix/3-browser-and-frontend/graphics-animation.md"


def check():
    manifest=json.loads((HERE.parent/"manifests/datawhalechina--easy-vibe.json").read_bytes())
    docs={r["path"]:r for r in manifest["files"] if r["path"].endswith(SUFFIX)}
    notes=[json.loads(s) for s in NOTE.read_text("utf8").splitlines()]
    earlier=NOTE.with_name(NOTE.stem+"-reread.json")
    reread=json.loads(earlier.read_bytes())
    assert len(notes)==6 and len(reread)==3
    for r in reread:
        file,line=r["previous"].split("#L")
        before=json.loads((ROOT/file).read_text("utf-8-sig").splitlines()[int(line)-1])
        assert all(r[k]==before[k] for k in ("path","blob_sha","commit","repository","canonical_path"))
        assert before["status"]=="duplicate" and r["status"]=="reread" and r["new_reading_credit"]==0
    notes=reread+notes
    original=json.loads(ORIGINAL.read_text("utf-8-sig").splitlines()[3])
    assert original["status"]=="full_text_read" and original["path"]=="docs/zh-cn"+SUFFIX
    assert len(docs)==10 and len(notes)==9
    editions={}
    for n,note in enumerate([original,*notes]):
        rec=docs.pop(note["path"])
        lang=note["path"].split("/")[1]
        assert all(note[k]==manifest[k] for k in ("repository","commit"))
        raw=(ROOT/".references/datawhalechina/easy-vibe"/rec["path"]).read_bytes()
        assert len(raw)==rec["bytes"] and sha256(raw).hexdigest()==rec["sha256"]
        assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==rec["blob_sha"]
        lines=raw.decode("utf8").splitlines()
        rows=[(i,s.strip()) for i,s in enumerate(lines,1) if s.strip()]
        assert len(rows)==93 and rows[-1][0]==len(lines)
        heads=[i for i,t in rows if t.startswith("## ")]
        widgets={i:t for i,t in rows if re.fullmatch(r"<\w+Demo\s*/>",t)}
        assert len(heads)==7 and len(widgets)==6 and sum(t.startswith("|") for i,t in rows)==9
        assert not any(t.startswith((chr(96)*3,"~~~")) for i,t in rows)
        if not n:
            canonical=rec
            tags=list(widgets.values())
            continue
        assert list(widgets.values())==tags
        assert note["status"]==("reread" if n<=3 else "duplicate") and note["type"]=="localized_translation"
        assert note["canonical_reading"]==ORIGINAL.relative_to(ROOT).as_posix()+"#L4"
        assert all(note["canonical_"+k]==canonical[k] for k in ("path","blob_sha"))
        assert all(note[k]==rec[k] for k in ("bytes","blob_sha"))
        assert note["observation"] and note["observation_lines"] and set(note["observation_lines"])<=dict(rows).keys()
        assert f"第 1 至 {len(lines)} 行" in note["read_scope"]
        assert note["verification"]==NOTE.with_suffix(".json").relative_to(ROOT).as_posix()
        if n==1:
            assert lang=="en"
            base=rows
            matches={}
        else:
            matches={i:j for (i,s),(j,t) in zip(rows,base,strict=True) if s==t}
            assert len(matches)==15 and "其余 78 行" in note["read_scope"]
        assert note["matched_nonempty_lines"]==len(matches)
        editions[lang]=dict(path=rec["path"],sha256=rec["sha256"],last=len(lines),headings=heads,
                            widget_lines=list(widgets),shared_en=matches,read_separately=len(rows)-len(matches))
    assert not docs
    return dict(commit=manifest["commit"],notes_sha256=sha256(NOTE.read_bytes()).hexdigest(),editions=editions,
                reread_sha256=sha256(earlier.read_bytes()).hexdigest(),new_mappings=6,reread=3,
                mapped=sum(len(e["shared_en"]) for e in editions.values()),
                read_separately=sum(e["read_separately"] for e in editions.values()),
                scope="略空行及行首尾空白，按相同非空行序号核对英译。另读差异与英译正文，不把译本另算原作。文件结构只证明对应关系，未验证组件行为或性能。")


if __name__=="__main__":
    assert __debug__
    report=check()
    NOTE.with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(len(report["editions"]),report["mapped"],report["read_separately"])
