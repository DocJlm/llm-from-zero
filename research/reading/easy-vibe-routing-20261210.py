"""Verify reading notes against the pinned routing translations. Never execute lesson code."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import re
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NOTE=Path(__file__).with_suffix(".jsonl")
ORIGINAL=HERE/"easy-vibe-root-35.jsonl"
SUFFIX="/appendix/3-browser-and-frontend/routing-navigation.md"
LANGS=["en","zh-tw","de-de","es-es","fr-fr","ar-sa","ja-jp","ko-kr","vi-vn"]


def parse(source,cache):
    raw=source.encode()
    digest=sha256(raw).hexdigest()
    if digest not in cache:
        p=subprocess.run(["node","--input-type=module","--check"],input=raw,capture_output=True,timeout=20)
        if p.returncode:
            assert p.returncode==1
            msg,=[s for s in p.stderr.decode("utf8").splitlines() if s.startswith("SyntaxError:")]
            cache[digest]=msg
        else:
            assert not p.stderr
            cache[digest]="parsed"
    return dict(sha256=digest,status=cache[digest])


def fragments(index,src):
    # Supply missing surrounding syntax only. Keep the original check alongside each variant.
    if index==2:
        a,b=src.splitlines()
        return ["const table = [\n"+a+",\n"+b+"\n]\n"]
    if index in (3,4,5):
        return ["const route = (\n"+src+")\n"]
    if index==12:
        p=src.index("const routes",src.index("const routes")+1)
        return [src[:p],src[p:]]
    if index==14:
        p=src.index("watch:")
        return ["const view = {\n"+src[:p]+",\n"+src[p:]+"}\n"]
    return []


def check(note=NOTE):
    manifest=json.loads((HERE.parent/"manifests/datawhalechina--easy-vibe.json").read_bytes())
    docs={r["path"]:r for r in manifest["files"] if r["path"].endswith(SUFFIX)}
    notes=[json.loads(s) for s in note.read_text("utf8").splitlines()]
    original=json.loads(ORIGINAL.read_text("utf-8-sig").splitlines()[0])
    assert original["status"]=="full_text_read" and original["path"]=="docs/zh-cn"+SUFFIX
    assert len(docs)==10 and len(notes)==len({n["path"] for n in notes}) and notes
    sources,editions,cache={},{},{}
    for n in [original,*notes]:
        path=n["path"]
        rec=docs[path]
        lang=path.split("/")[1]
        assert all(n[k]==manifest[k] for k in ("repository","commit"))
        raw=(ROOT/".references/datawhalechina/easy-vibe"/path).read_bytes()
        assert len(raw)==rec["bytes"] and sha256(raw).hexdigest()==rec["sha256"]
        assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==rec["blob_sha"]
        lines=raw.decode("utf8").splitlines()
        rows=[(i,t.strip()) for i,t in enumerate(lines,1) if t.strip()]
        heads=[i for i,t in rows if t.startswith("## ")]
        widgets={i:t for i,t in rows if re.fullmatch(r"<\w+Demo\s*/>",t)}
        fences=[(i,t[3:]) for i,t in rows if t.startswith(chr(96)*3)]
        assert len(rows)==740 and rows[-1][0]==len(lines)
        assert (len(heads),len(widgets),len(fences))==(7,4,52)
        assert sum(t.startswith("|") for i,t in rows)==41
        assert sum(t.startswith("### ") for i,t in rows)==18
        sources[lang]=rows
        if lang=="zh-cn":
            canonical=rec
            tags=list(widgets.values())
            languages=[t for i,t in fences]
            continue
        assert lang in LANGS and list(widgets.values())==tags and [t for i,t in fences]==languages
        assert n["status"]=="duplicate" and n["type"]=="localized_translation"
        assert n["canonical_reading"]==ORIGINAL.relative_to(ROOT).as_posix()+"#L1"
        assert all(n["canonical_"+k]==canonical[k] for k in ("path","blob_sha"))
        assert all(n[k]==rec[k] for k in ("bytes","blob_sha"))
        assert n["observation"] and n["observation_lines"] and set(n["observation_lines"])<=dict(rows).keys()
        assert f"第 1 至 {len(lines)} 行" in n["read_scope"]
        assert n["verification"]==note.with_suffix(".json").relative_to(ROOT).as_posix()
        ref=None if lang=="en" else "zh-cn" if lang=="zh-tw" else "en"
        shared={i:j for (i,v),(j,t) in zip(rows,sources[ref],strict=True) if v==t} if ref else {}
        assert n["matched_nonempty_lines"]==len(shared) and n["compared_to"]==ref
        assert f"逐行读 {len(rows)-len(shared)} 个非空行" in n["read_scope"]
        checks,js=[],[]
        for (start,kind),(end,closing) in zip(fences[::2],fences[1::2],strict=True):
            assert not closing and kind in ("javascript","nginx","apache","")
            if kind!="javascript":continue
            src="\n".join(lines[start:end-1])+"\n"
            js.append(src)
            full=parse(src,cache)
            extra=[parse(s,cache) for s in fragments(len(js),src)]
            assert all(r["status"]=="parsed" for r in extra)
            assert bool(extra)==(full["status"]!="parsed"),(start,full)
            checks.append(dict(line=start,original=full,contextual=extra))
        assert len(js)==15
        assert all(s in js[5] for s in ("r.path === hash","'/products/:id'","navigate('/products/123')"))
        assert "r.path === path" in js[7] and "this.matchRoute(path)" in js[9]
        assert not re.search(r"^\s*matchRoute\s*\(",js[9],re.M)
        editions[lang]=dict(path=path,sha256=rec["sha256"],last=len(lines),headings=heads,
            widget_lines=list(widgets),compared_to=ref,shared=shared,read_separately=len(rows)-len(shared),checks=checks)
    checks=[c for e in editions.values() for c in e["checks"]]
    return dict(commit=manifest["commit"],notes_sha256=sha256(note.read_bytes()).hexdigest(),editions=editions,
        mapped=sum(len(e["shared"]) for e in editions.values()),read_separately=sum(e["read_separately"] for e in editions.values()),
        node=subprocess.check_output(["node","--version"],text=True).strip(),command="node --input-type=module --check",
        js_blocks=len(checks),distinct_originals=len({c["original"]["sha256"] for c in checks}),
        standalone_failures=sum(c["original"]["status"]!="parsed" for c in checks),
        contextual_checks=sum(len(c["contextual"]) for c in checks),
        scope="以去首尾空白后的非空行序号对齐。逐段解析原始 JavaScript，另给配置片段加外围语法，拆开并排写法。只核语法和指定字符串，不运行代码、不配置服务器、不测试上游组件。")


if __name__=="__main__":
    assert __debug__
    report=check()
    NOTE.with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print({k:v for k,v in report.items() if k not in ("editions","scope")})
