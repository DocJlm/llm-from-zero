"""Verify reading notes against the pinned TypeScript translations. Never execute lesson code."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import re
import subprocess
from difflib import SequenceMatcher
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NOTE=Path(__file__).with_suffix(".jsonl")
ORIGINAL=HERE/"easy-vibe-root-22.jsonl"
SUFFIX="/appendix/3-browser-and-frontend/typescript.md"
LANGS=["en","zh-tw","de-de","es-es","fr-fr","ar-sa","ja-jp","ko-kr","vi-vn"]


TSC=ROOT/".references/field-evidence/ts/node_modules/typescript/bin/tsc"


def compile_blocks(blocks):
    # One module per fence. Run the unmodified examples first, then the two assignment probes.
    with TemporaryDirectory() as d:
        work=Path(d)
        sources={k:v for k,v in blocks.items()}
        for k,v in blocks.items():
            if "type RequiredUser = Required<PartialUser>" in v:
                for label,value in (("text",'"abc"'),("num","12")):
                    sources[k+label]=v+f'const checkName: RequiredUser["name"] = {value}\n'
        assert sum(k.endswith("num") for k in sources)==len(blocks)//21
        for k,v in sources.items():
            (work/(k+".ts")).write_bytes(v.encode())
        cmd=["node",str(TSC)]
        assert subprocess.check_output([*cmd,"--version"],text=True).strip()=="Version 5.9.3"
        flags=["--noEmit","--strict","--pretty","false","--moduleDetection","force","--target","ES2022","--noUncheckedIndexedAccess","--skipLibCheck"]
        proc=subprocess.run([*cmd,*flags,*[k+".ts" for k in sources]],cwd=work,capture_output=True,timeout=120)
        assert not proc.stderr and proc.returncode in (1,2),proc.stderr
        issues={k:[] for k in sources}
        for line in proc.stdout.decode("utf8").splitlines():
            if line.startswith(" "):continue
            m=re.match(r"^([\w-]+)\.ts\((\d+),(\d+)\): error TS(\d+):",line)
            assert m,line
            k,i,j,code=m.groups()
            issues[k].append([int(i),int(j),int(code)])
        for k in blocks:
            if k+"num" in issues:
                assert not issues[k] and not issues[k+"text"]
                assert issues[k+"num"]==[[len(blocks[k].splitlines())+1,7,2322]],issues[k+"num"]
        return flags,issues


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
    sources,editions,blocks={},{},{}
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
        assert len(rows)==637 and rows[-1][0]==len(lines)
        assert (len(heads),len(widgets),len(fences))==(8,4,50)
        assert sum(t.startswith("|") for i,t in rows)==31
        assert sum(t.startswith("### ") for i,t in rows)==20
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
            assert not closing and kind in ("typescript","","bash","json")
            src="\n".join(lines[start:end-1])+"\n"
            item=dict(line=start,kind=kind,sha256=sha256(src.encode()).hexdigest())
            if kind=="typescript":
                key=lang+"-"+str(start)
                blocks[key]=src
                item["module"]=key
            checks.append(item)
        assert [sum(c["kind"]==kind for c in checks) for kind in ("typescript","","bash","json")]==[21,2,1,1]
        line,=[i for i,t in rows if "type RequiredUser = Required<PartialUser>" in t]
        match=re.search(r"name: (number|string);",lines[line])
        assert match
        editions[lang]=dict(path=path,sha256=rec["sha256"],last=len(lines),headings=heads,
            widget_lines=list(widgets),compared_to=ref,shared=shared,read_separately=len(rows)-len(shared),
            checks=checks,comment_line=line+1,comment_name=match[1])
    flags,issues=compile_blocks(blocks)
    for e in editions.values():
        for c in e["checks"]:
            if "module" not in c:continue
            k=c["module"]
            c["diagnostics"]=issues[k]
            if k+"num" in issues:
                c["assignment"]={"string":issues[k+"text"],"number":issues[k+"num"]}
    return dict(commit=manifest["commit"],notes_sha256=sha256(note.read_bytes()).hexdigest(),editions=editions,
        mapped=sum(len(e["shared"]) for e in editions.values()),read_separately=sum(e["read_separately"] for e in editions.values()),
        typescript="5.9.3",flags=flags,tsc_sha256=sha256((TSC.parents[1]/"lib/_tsc.js").read_bytes()).hexdigest(),
        fences=sum(len(e["checks"]) for e in editions.values()),modules=len(blocks),
        modules_with_diagnostics=sum(bool(issues[k]) for k in blocks),
        disputed_comments=[k for k,e in editions.items() if e["comment_name"]!="string"],
        scope="只对去首尾空白后相同的非空行按顺序去重。每个 TypeScript 围栏作为单独模块做严格静态检查，另在工具类型副本追加字符串和数字两种赋值。诊断为块内行、列、错误号，含有意反例、上下文缺失和同块多例，不按错误数评价版本。两段提示词、命令与配置仅核读。不运行上游代码或读取演示组件源码。")


if __name__=="__main__":
    assert __debug__
    report=check()
    NOTE.with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print({k:v for k,v in report.items() if k not in ("editions","scope")})
