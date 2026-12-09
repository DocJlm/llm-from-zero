"""Verify nine translated editions and map unchanged lines to previously read passages."""
import hashlib
import json
from pathlib import Path
import re
import runpy

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FIRST=runpy.run_path(str(HERE/"easy-vibe-debug-a-20261210.py"))
SNAPSHOT=ROOT/".references/datawhalechina/easy-vibe"


def lines(path):
    return [(i,line.strip()) for i,line in enumerate((SNAPSHOT/path).read_text("utf8").splitlines(),1) if line.strip()]


def verify():
    manifest=json.loads((HERE.parent/"manifests/datawhalechina--easy-vibe.json").read_bytes())
    entries={r["path"]:r for r in manifest["files"]}
    source,*references=FIRST["input_versions"]()
    lookup={}
    for ref in references:
        for pos,(n,s) in enumerate(lines(ref["path"])):
            lookup.setdefault(s,[]).append((ref["path"].split("/")[1],n,pos))
    result=[]
    for line in Path(__file__).with_suffix(".jsonl").read_text("utf8").splitlines():
        record=json.loads(line)
        path=record["path"]
        locale=path.split("/")[1]
        assert path==source["path"].replace("zh-cn",locale)
        raw=(SNAPSHOT/path).read_bytes()
        assert record["commit"]==manifest["commit"] and record["repository"]==manifest["repository"]
        assert record["bytes"]==entries[path]["bytes"]==len(raw)
        assert record["blob_sha"]==entries[path]["blob_sha"]==hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        assert hashlib.sha256(raw).hexdigest()==entries[path]["sha256"]
        assert record["canonical_blob_sha"]==source["blob"] and record["canonical_path"]==source["path"]
        body=lines(path)
        shared={}
        for pos,(n,s) in enumerate(body):
            if s in lookup:
                language,index,_=min(lookup[s],key=lambda v:abs(v[2]-pos))
                shared[n]=f"{language}:{index}"
        assert len(body)==316 and len(shared)==(75 if locale in ("de-de","ja-jp") else 74)
        assert str(len(shared))+"行" in record["read_scope"]
        headings=[n for n,s in body if s.startswith("## ")]
        fences=[n for n,s in body if s.startswith(chr(96)*3)]
        assert len(headings)==8 and len(fences)==22
        assert str(body[-1][0])+" 行" in record["read_scope"]
        assert [m[1] for n,s in body if (m:=re.match(r"^### (\d+\.\d+)",s))]==[
            f"{part}.{section}" for part in range(1,6) for section in range(1,5)]
        result.append(dict(path=path,sha256=entries[path]["sha256"],nonempty=len(body),headings=headings,
                           code_fences=fences,distinct_from_references=len(body)-len(shared),shared=shared))
    assert len({r["path"] for r in result})==7
    return dict(source=source,references=references,translations=result,
                sources=["https://git-scm.com/docs/git-bisect","https://git-scm.com/docs/git-revert"],
                scope="shared 把去掉首尾空白后完全相同的行映射到英或繁中译本。只核对 Git 两页中二分定位和反向提交的说明，未操作上游工具。")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("run without -O")
    evidence=verify()
    Path(__file__).with_suffix(".json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print([(r["path"].split("/")[1],r["distinct_from_references"]) for r in evidence["translations"]])
