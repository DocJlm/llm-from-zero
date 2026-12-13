"""Reconcile the current page source with the previous inventory and the actual SSR pre elements."""
from collections import Counter
from importlib import import_module
import json
from pathlib import Path
import sys

fence=import_module("reader-code-blocks")
HERE=fence.HERE
HEAD="50ef040e12eaad1979858139235bea6a5bc3f79b"
PREVIOUS=HERE/"reader-code-blocks.json"
EXPECTED={"lab-practice-audit","lab-count-model-parameters","course-inference-model-service",
          "model-qwen3","course-retrieval-grounded-answers"}


def check(work,mode):
    assert mode in ("normal","pages")
    receipt=work/(mode+"-preview.json")
    build=fence.get(receipt)
    assert build["driver"]==fence.digest((HERE/"local-book-preview.mjs").read_bytes())
    assert build["commit"]==HEAD and not build["uploaded"] and not build["deployable"] and build["kind"]==mode
    original=fence.get(PREVIOUS)
    prev={p["id"]:p for p in original["rows"]}
    catalog=json.loads(fence.git("show",HEAD+":"+fence.CAT))
    assert len(catalog)==original["articles"]
    changes=[]
    groups=[]
    syntax=[]
    totals=Counter()
    parsed=0
    for page,raw in fence.sources(HEAD,catalog):
        key=page["id"]
        data=fence.blocks(raw)
        totals.update(t[0] for t in data)
        snippets=[t for t in data if t[0]!="mermaid"]
        rendered=fence.ssr(work/mode/"zh-cn"/(page["slug"]+".html"))
        if not snippets:
            assert key not in prev and not rendered
            continue
        entries=[]
        for old,(lang,code,first,last),(label,shown) in zip(prev[key]["blocks"],snippets,rendered,strict=True):
            assert label==lang==old["language"]
            preserve=lang=="text" and code.endswith("\n\n")
            expected=code if preserve else code.removesuffix("\n")
            assert shown==expected,(key,first,repr(shown[-64:]),repr(expected[-64:]))
            copied=fence.copied(label,shown)
            entry=dict(language=lang,first=first,last=last,source=fence.digest(code.encode()),
                       text=fence.digest(shown.encode()),copied=fence.digest(copied.encode()))
            entries.append(entry)
            if entry["copied"]!=old["copied"]:
                changes.append(dict(id=key,language=lang,first=first,was=old["copied"],now=entry["copied"],
                                    length=len(copied.encode()),final_lf=len(copied)-len(copied.rstrip("\n"))))
                assert (lang=="python" and entry["source"]!=old["source"]) or (
                    preserve and copied==code and entry["source"]==old["source"] and
                    fence.digest(code[:-2].encode())==old["copied"])
            else:
                assert entry["source"]==old["source"]
            if lang=="python":
                try:
                    compile(copied,page["slug"]+".md","exec")
                    parsed+=1
                except SyntaxError as e:
                    syntax.append(dict(id=key,first=first,reason=e.msg,offset=e.lineno))
        groups.append(dict(id=key,path=page["slug"],source=fence.digest(raw),blocks=entries))
    assert Counter(r["id"] for r in changes)==Counter(EXPECTED)
    assert Counter((e["id"],e["first"]) for e in syntax)==Counter([
        ("course-python-exceptions-debugging",65),("course-python-classes-objects",372),
        ("course-python-git-reading-projects",380),("course-python-git-reading-projects",386)])
    assert totals==original["counts"] and parsed+len(syntax)==totals["python"]
    assert len(groups)==len(prev)
    result=dict(baseline=HEAD,prior=fence.digest(PREVIOUS.read_bytes()),driver=fence.digest(Path(__file__).read_bytes()),
                mode=mode,rendering={mode:fence.digest(receipt.read_bytes())},compiler=sys.version.split()[0],
                counts=totals,rows=groups,compiled=parsed,syntax=syntax,changed=changes)
    target=work/(mode+"-copy-input.json")
    target.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    small={k:v for k,v in result.items() if k!="rows"}
    small.update(inventory=fence.digest(target.read_bytes()),row_digest=fence.digest(json.dumps(groups).encode()))
    (HERE/("code-review-blocks-"+mode+".json")).write_bytes((json.dumps(small,ensure_ascii=False,indent=2)+"\n").encode())
    print(mode,parsed,"simple compilation checks",[(q["id"],q["final_lf"]) for q in changes])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    check(Path(sys.argv[1]),sys.argv[2])
