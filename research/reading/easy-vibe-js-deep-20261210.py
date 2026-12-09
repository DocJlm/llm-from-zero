"""Check the pinned JS lesson and its localized examples without executing upstream code."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import re
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NOTE=Path(__file__).with_suffix(".jsonl")
ORIGINAL=HERE/"easy-vibe-root-33.jsonl"
SUFFIX="/appendix/3-browser-and-frontend/javascript-deep-dive.md"


def parse_only(source,checked):
    raw=source.encode()
    key=sha256(raw).hexdigest()
    if key not in checked:
        result=subprocess.run(["node","--input-type=module","--check"],input=raw,
                              capture_output=True,timeout=15)
        error=result.stderr.decode("utf8","replace")
        if result.returncode:
            assert result.returncode==1 and "SyntaxError:" in error,error
            kind="duplicate declaration" if "has already been declared" in error else "JSX" if "Unexpected token '<'" in error else None
            assert kind,error
        else:
            assert not error
            kind="parsed"
        checked[key]=kind
    return key


def check():
    manifest=json.loads((HERE.parent/"manifests/datawhalechina--easy-vibe.json").read_bytes())
    docs={r["path"]:r for r in manifest["files"] if r["path"].endswith(SUFFIX)}
    notes=[json.loads(s) for s in NOTE.read_text("utf8").splitlines()]
    original=json.loads(ORIGINAL.read_text("utf-8-sig").splitlines()[0])
    assert original["status"]=="full_text_read" and original["path"]=="docs/zh-cn"+SUFFIX
    assert len(docs)==10 and len(notes)==9
    assert [n["path"].split("/")[1] for n in notes[:2]]==["en","zh-tw"]
    editions,refs,checked={},{},{}
    for n,note in enumerate([original,*notes]):
        rec=docs.pop(note["path"])
        lang=note["path"].split("/")[1]
        assert all(note[k]==manifest[k] for k in ("repository","commit"))
        raw=(ROOT/".references/datawhalechina/easy-vibe"/rec["path"]).read_bytes()
        assert len(raw)==rec["bytes"] and sha256(raw).hexdigest()==rec["sha256"]
        assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==rec["blob_sha"]
        lines=raw.decode("utf8").splitlines()
        rows=[(i,t.strip()) for i,t in enumerate(lines,1) if t.strip()]
        heads=[i for i,t in rows if t.startswith("## ")]
        widgets={i:t for i,t in rows if re.fullmatch(r"<\w+Demo\s*/>",t)}
        fences=[(i,t[3:]) for i,t in rows if t.startswith(chr(96)*3)]
        assert len(rows)==619 and rows[-1][0]==len(lines)
        assert (len(heads),len(widgets),len(fences))==(5,8,68)
        assert sum(t.startswith("|") for i,t in rows)==55
        assert sum(t.startswith("### ") for i,t in rows)==24
        if not n:
            canonical=rec
            tags=list(widgets.values())
            languages=[t for i,t in fences]
            continue
        assert list(widgets.values())==tags and [t for i,t in fences]==languages
        assert note["status"]=="duplicate" and note["type"]=="localized_translation"
        assert note["canonical_reading"]==ORIGINAL.relative_to(ROOT).as_posix()+"#L1"
        assert all(note["canonical_"+k]==canonical[k] for k in ("path","blob_sha"))
        assert all(note[k]==rec[k] for k in ("bytes","blob_sha"))
        assert note["observation"] and note["observation_lines"] and set(note["observation_lines"])<=dict(rows).keys()
        assert f"第 1 至 {len(lines)} 行" in note["read_scope"]
        assert note["verification"]==NOTE.with_suffix(".json").relative_to(ROOT).as_posix()
        shared={}
        for j,(i,t) in enumerate(rows):
            for k,base in refs.items():
                if base[j][1]==t:
                    shared[i]=f"{k}:{base[j][0]}"
                    break
        assert note["matched_nonempty_lines"]==len(shared)
        if lang in ("en","zh-tw"):
            refs[lang]=rows
        if n>1:
            assert f"其余 {len(rows)-len(shared)} 行" in note["read_scope"]
        blocks={}
        for (start,kind),(end,close) in zip(fences[::2],fences[1::2],strict=True):
            assert not close and kind in ("javascript","html")
            if kind=="javascript":
                blocks[start]=parse_only("\n".join(lines[start:end-1])+"\n",checked)
        assert len(blocks)==33
        errors={i:checked[k] for i,k in blocks.items() if checked[k]!="parsed"}
        editions[lang]=dict(path=rec["path"],sha256=rec["sha256"],last=len(lines),headings=heads,
                            widget_lines=list(widgets),shared=shared,read_separately=len(rows)-len(shared),
                            js_sha256_by_fence=blocks,parse_failures=errors)
    assert not docs
    return dict(commit=manifest["commit"],notes_sha256=sha256(NOTE.read_bytes()).hexdigest(),editions=editions,
                mapped=sum(len(e["shared"]) for e in editions.values()),
                read_separately=sum(e["read_separately"] for e in editions.values()),
                node=subprocess.check_output(["node","--version"],text=True).strip(),
                command="node --input-type=module --check",distinct_blocks=len(checked),
                js_blocks=sum(len(e["js_sha256_by_fence"]) for e in editions.values()),
                parse_failures=sum(len(e["parse_failures"]) for e in editions.values()),
                scope="略空行及行首尾空白，按非空行序号核对已读英译和繁中。译本不计新原作。对九份译文的 JavaScript 围栏分别按原行内容加末换行做独立模块语法检查，按代码摘要去重。未运行代码或检查 HTML 运行效果。解析失败含替代写法和 JSX，不能视作课程错误率。")


if __name__=="__main__":
    assert __debug__
    result=check()
    NOTE.with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print({k:v for k,v in result.items() if k not in ("editions","scope")})
    print(result["editions"]["en"]["parse_failures"])
