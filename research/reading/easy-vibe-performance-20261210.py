"""Verify reading notes against the pinned web performance translations. Never execute lesson code."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import re
import subprocess
from difflib import SequenceMatcher
from importlib import import_module

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NOTE=Path(__file__).with_suffix(".jsonl")
ORIGINAL=HERE/"easy-vibe-root-35.jsonl"
SUFFIX="/appendix/3-browser-and-frontend/web-performance.md"
LANGS=["en","zh-tw","de-de","es-es","fr-fr","ar-sa","ja-jp","ko-kr","vi-vn"]


parse=import_module("easy-vibe-routing-20261210").parse


def compare(source,rows):
    match=SequenceMatcher(None,[s for i,s in source],[s for i,s in rows],autojunk=False)
    return {rows[b+k][0]:source[a+k][0] for a,b,n in match.get_matching_blocks() for k in range(n)}


def check(note=NOTE):
    manifest=json.loads((HERE.parent/"manifests/datawhalechina--easy-vibe.json").read_bytes())
    docs={r["path"]:r for r in manifest["files"] if r["path"].endswith(SUFFIX)}
    notes=[json.loads(s) for s in note.read_text("utf8").splitlines()]
    original=json.loads(ORIGINAL.read_text("utf-8-sig").splitlines()[1])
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
        assert len(rows)==602 and rows[-1][0]==len(lines)
        assert (len(heads),len(widgets),len(fences))==(7,4,48)
        assert sum(t.startswith("|") for i,t in rows)==24
        assert sum(t.startswith("### ") for i,t in rows)==23
        sources[lang]=rows
        if lang=="zh-cn":
            canonical=rec
            tags=list(widgets.values())
            languages=[t for i,t in fences]
            continue
        assert lang in LANGS and list(widgets.values())==tags and [t for i,t in fences]==languages
        assert n["status"]=="duplicate" and n["type"]=="localized_translation"
        assert n["canonical_reading"]==ORIGINAL.relative_to(ROOT).as_posix()+"#L2"
        assert all(n["canonical_"+k]==canonical[k] for k in ("path","blob_sha"))
        assert all(n[k]==rec[k] for k in ("bytes","blob_sha"))
        assert n["observation"] and n["observation_lines"] and set(n["observation_lines"])<=dict(rows).keys()
        assert f"第 1 至 {len(lines)} 行" in n["read_scope"]
        assert n["verification"]==note.with_suffix(".json").relative_to(ROOT).as_posix()
        ref=None if lang=="en" else "zh-cn" if lang=="zh-tw" else "en"
        shared=compare(sources[ref],rows) if ref else {}
        assert n["matched_nonempty_lines"]==len(shared) and n["compared_to"]==ref
        assert f"逐行读 {len(rows)-len(shared)} 个非空行" in n["read_scope"]
        checks=[]
        for (start,kind),(end,closing) in zip(fences[::2],fences[1::2],strict=True):
            assert not closing and kind in ("js","html","vue","css","bash","yaml","")
            src="\n".join(lines[start:end-1])+"\n"
            item=dict(line=start,kind=kind,sha256=sha256(src.encode()).hexdigest())
            if kind=="js":
                item["module"]=parse(src,cache)
                if "const About =" in src:
                    idx=src.index("const About =")
                    item["alternatives"]=[parse(part,cache) for part in (src[:idx],src[idx:])]
                    assert all(m["status"]=="parsed" for m in item["alternatives"])
                    assert "already been declared" in item["module"]["status"]
            checks.append(item)
        assert [sum(c["kind"]==kind for c in checks) for kind in ("js","html","vue","css","bash","yaml","")]==[7,9,2,1,3,1,1]
        assert sum(c.get("module",{}).get("status","parsed")!="parsed" for c in checks)==1
        assert sum("alternatives" in c for c in checks)==1
        markers=['data-src="real-image.jpg"',':items="items"',':items="10000"',"chunkSizeWarningLimit: 200",
                 "https://staging.example.com","loadEventEnd - perfData.fetchStart",
                 "getEntriesByType('largest-contentful-paint')","url: window.location.href",
                 "worker.postMessage","will-change: transform"]
        spans={term:[i for i,s in rows if term in s] for term in markers}
        assert all(spans.values()) and len(spans[markers[0]])==2,spans
        editions[lang]=dict(path=path,sha256=rec["sha256"],last=len(lines),headings=heads,
            widget_lines=list(widgets),compared_to=ref,shared=shared,read_separately=len(rows)-len(shared),
            checks=checks,markers=spans)
    checks=[c for e in editions.values() for c in e["checks"]]
    modules=[c["module"] for c in checks if "module" in c]
    return dict(commit=manifest["commit"],notes_sha256=sha256(note.read_bytes()).hexdigest(),editions=editions,
        mapped=sum(len(e["shared"]) for e in editions.values()),read_separately=sum(e["read_separately"] for e in editions.values()),
        node=subprocess.check_output(["node","--version"],text=True).strip(),command="node --input-type=module --check",
        fences=len(checks),modules=len(modules),distinct_modules=len(cache),
        standalone_failures=sum(c["status"]!="parsed" for c in modules),
        alternatives=sum(len(c.get("alternatives",[])) for c in checks),
        scope="按非空行顺序核对重复内容，忽略行首尾空白。仅以 Node 静态解析 js 围栏，另将路由的改前改后按第二次 About 声明拆开复核，按文本摘要复用结果。未执行上游代码、采集用户数据、运行性能工具或读取演示组件源码。比例与耗时保留为教程说法。")


if __name__=="__main__":
    assert __debug__
    report=check()
    NOTE.with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print({k:v for k,v in report.items() if k not in ("editions","scope")})
