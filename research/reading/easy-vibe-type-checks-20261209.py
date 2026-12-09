"""Verify translated editions and run original local examples with Python, Node and tsc 5.9.3."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/".references/datawhalechina/easy-vibe"
MANIFEST=json.loads((ROOT/"research/manifests/datawhalechina--easy-vibe.json").read_bytes())
BLOBS={r["path"]:r["blob_sha"] for r in MANIFEST["files"]}


def inspect(path):
    data=(BASE/path).read_bytes()
    digest=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
    assert BLOBS[path]==digest
    lines=data.decode("utf8").splitlines()
    def hits(fragment):
        return [i for i,s in enumerate(lines,1) if fragment in s]
    return dict(path=path,blob=digest,lines=len(lines),
                headings=[i for i,s in enumerate(lines,1) if s.startswith("## ")],
                table_lines=sum(s.startswith("|") for s in lines),
                widgets=[s for s in lines if re.fullmatch(r"<\w+\s*/>",s)],
                addition=hits('"1" + 1'),generic=hits('first<T>'),strict=hits("strict: true"),
                reading_links=[i for i,s in enumerate(lines,1) if "](http" in s])


def translations():
    rows=[json.loads(s) for s in Path(__file__).with_suffix(".jsonl").read_text("utf8").splitlines()]
    assert [r["path"].split("/")[1] for r in rows]==["ar-sa","de-de","fr-fr","ja-jp","ko-kr"]
    canon=inspect(rows[0]["canonical_path"])
    note=ROOT/"research/reading/easy-vibe-root-05.jsonl"
    ref=json.loads(note.read_text("utf-8-sig").splitlines()[0])
    assert ref["path"]==canon["path"] and ref["status"]=="full_text_read"
    details=[]
    for r in rows:
        doc=inspect(r["path"])
        brief="/ar-sa/" in doc["path"]
        assert r["commit"]==ref["commit"]==MANIFEST["commit"] and doc["blob"]==r["blob_sha"]
        assert (r["canonical_path"],r["canonical_blob_sha"])==(canon["path"],canon["blob"])
        assert doc["widgets"]==canon["widgets"] and len(doc["widgets"])==7
        assert len(doc["headings"])==10 and doc["addition"] and doc["strict"]
        assert doc["table_lines"]==(21 if brief else 47)
        assert len(doc["reading_links"])==(4 if brief else 5)
        assert bool(doc["generic"])!=brief
        details.append(doc)
    return dict(canonical=canon,translations=details)


def python_demo():
    try:
        "1"+1
    except TypeError as exc:
        error=type(exc).__name__
    else:
        raise AssertionError("expected mixed addition to fail")

    def label(count:int)->int:
        return count
    out=label("1")
    assert out=="1" and 1+0.5==1.5
    return dict(version=sys.version.split()[0],mixed_add=error,numeric_add=1+0.5,
                annotated_result=out,annotated_type=type(out).__name__)


BAD="""function headItem<T>(xs: T[]): T { return xs[0] }
const empty: number[] = []
const declared: number = headItem(empty)
console.log(JSON.stringify({empty:typeof declared,zero:headItem([0]),fallback:declared ?? 9}))
"""
GOOD="""function headItem<T>(xs: T[]): T | undefined { return xs[0] }
const empty: number[] = []
const actual = headItem(empty)
console.log(JSON.stringify({empty:typeof actual,zero:headItem([0]) ?? 9,fallback:actual ?? 9}))
"""
JS="""const n = "1"
console.log(JSON.stringify({sum:n+1,division:"6"/2,equal:n===1,missing:({})?.count ?? 9,
zero:({count:0})?.count ?? 9,wrongType:({count:n})?.count ?? 9}))"""


def compiled(tsc,work):
    def run(*args,code=0):
        r=subprocess.run(["node",*args],cwd=work,capture_output=True,text=True,encoding="utf8",timeout=40)
        if r.returncode!=code:
            raise RuntimeError((r.stdout+r.stderr)[:1200])
        return r.stdout.strip()
    version=run(tsc,"--version")
    assert version=="Version 5.9.3"
    (work/"tsconfig.json").write_text(json.dumps(dict(compilerOptions=dict(types=[],target="ES2022",strict=True,
                  noEmitOnError=True,skipLibCheck=True),files=["check.ts"])),"utf8")
    flags=[tsc,"--project",".","--pretty","false"]
    checks=[]
    for src,checked,code in [(BAD,False,0),(BAD,True,1),(GOOD,True,0)]:
        (work/"check.ts").write_text(src,"utf8")
        log=run(*flags,"--noUncheckedIndexedAccess",str(checked).lower(),code=code)
        runtime=None
        if code:
            assert "TS2322" in log and "undefined" in log and log.count("error TS")==1
        else:
            assert not log
            runtime=json.loads(run("check.js"))
            assert runtime==dict(empty="undefined",zero=0,fallback=9)
        checks.append(dict(source="maybe_missing" if src==GOOD else "unconditional",
                           strict=True,noUncheckedIndexedAccess=checked,exit=code,diagnostic=log,runtime=runtime))
    js=json.loads(run("-e",JS))
    assert js==dict(sum="11",division=3,equal=False,missing=9,zero=0,wrongType="1")
    return dict(node=run("--version"),typescript=version,compilations=checks,javascript=js)


if __name__=="__main__":
    assert __debug__
    report=translations()
    report["python"]=python_demo()
    with tempfile.TemporaryDirectory() as folder:
        report.update(compiled(str(Path(sys.argv[1]).resolve(strict=True)),Path(folder)))
    report["scope"]="核 Markdown 版本映射。只编译和运行自写最小例，未加载上游 Vue 组件或运行其他语言示例。"
    report["references"]=["https://www.typescriptlang.org/docs/handbook/release-notes/typescript-4-1.html#checked-indexed-accesses---nouncheckedindexedaccess",
                          "https://docs.python.org/3/library/typing.html"]
    report["runner_sha256"]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    Path(__file__).with_suffix(".json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf8",newline="\n")
    print(len(report["translations"]),report["typescript"],[c["exit"] for c in report["compilations"]])
