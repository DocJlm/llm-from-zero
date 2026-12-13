"""Observe what hydrated VitePress copy buttons send to a stub, without reading or writing the system clipboard."""
from collections import Counter
from importlib import import_module
import json
from pathlib import Path
import sys
from part17_reader_zip import HERE,digest,read,write

exercise=import_module("kimi-sparse").exercise
template=HERE/"reader-code-copy.js"
original=HERE/"reader-code-blocks.json"


def check(work,mode,port,cli,*,updated=False):
    inventory=work/(mode+"-copy-input.json") if updated else original
    prefix="code-review" if updated else "reader-code"
    assert mode in ("normal","pages")
    base=f"http://127.0.0.1:{port}/llm-from-zero/"
    source=read(inventory)
    stamp=work/(mode+"-preview.json")
    assert digest(stamp)==source["rendering"][mode]
    assert read(stamp)["commit"]==source["baseline"] and not read(stamp)["uploaded"]
    observed=[]
    rows=source["rows"]
    totals=Counter()
    for index in range(0,len(rows),32):
        batch=rows[index:index+32]
        plan=dict(base=base,cases=[dict(id=row["id"],path=row["path"]) for row in batch])
        runner=work/(mode+f"-copy-{index:04d}.js")
        runner.write_text(template.read_text("utf8").replace("__CONFIG__",json.dumps(plan)),"utf8")
        target=runner.with_suffix(".json")
        expected=dict(stamp=digest(stamp),runner=digest(runner),inventory=digest(inventory))
        if target.exists():
            receipt=read(target)
            assert receipt["source"]==expected,runner
            result=receipt["result"]
        else:
            result=exercise(cli,runner)
        assert not result["errors"],(index,result["errors"][:5])
        for page,entry in zip(batch,result["writes"],strict=True):
            assert page["id"]==entry["id"]
            for block,measured in zip(page["blocks"],entry["results"],strict=True):
                assert block["text"]==measured["text"],(page["id"],block["first"],"text")
                assert block["copied"]==measured["copied"],(page["id"],block["first"],"copied")
                assert measured["feedback"] and measured["title"]=="复制代码",(page["id"],block["first"],measured)
                totals[block["language"]]+=1
        if not target.exists():
            write(target,dict(source=expected,result=result))
        observed.append(dict(first=index,pages=len(batch),receipt=digest(target),script=digest(runner)))
        print(mode,index+len(batch),totals.total(),flush=True)
    assert totals=={k:v for k,v in source["counts"].items() if k!="mermaid"}
    write(HERE/(prefix+"-copy-"+mode+".json"),dict(baseline=source["baseline"],mode=mode,local_only=True,
          port=port,stamp=digest(stamp),inventory=digest(inventory),scripts={p.name:digest(p) for p in
          (Path(__file__),template,HERE/"kimi-sparse.py")},observed=observed,counts=totals,pages=len(rows),
          total=totals.total(),system_clipboard=False,method="HTMLElement.click on hydrated VitePress code buttons including collapsed sections. In-page stub captures writeText. No program execution."))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    assert len(sys.argv)==5 or sys.argv[5:]==["--updated"]
    check(Path(sys.argv[1]),sys.argv[2],int(sys.argv[3]),sys.argv[4],updated=len(sys.argv)==6)
