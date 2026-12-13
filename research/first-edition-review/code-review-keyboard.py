"""Keyboard interaction on the five repaired blocks. Capture browser writeText in memory only."""
from importlib import import_module
from pathlib import Path
import json
import sys
from part17_reader_zip import HERE,read,digest,write

exercise=import_module("kimi-sparse").exercise
script=HERE/"code-review-keyboard.js"


def run(work,mode,port,cli):
    stamp=work/(mode+"-preview.json")
    plan=read(work/(mode+"-copy-input.json"))
    assert plan["rendering"][mode]==digest(stamp)
    assert plan["baseline"]==read(stamp)["commit"] and read(stamp)["kind"]==mode
    assert not read(stamp)["uploaded"] and not read(stamp)["deployable"]
    targets=[]
    for item in plan["changed"]:
        row,=[r for r in plan["rows"] if r["id"]==item["id"]]
        index,=[i for i,b in enumerate(row["blocks"]) if b["first"]==item["first"]]
        targets.append(dict(path=row["path"],index=index,id=row["id"]))
    base=f"http://127.0.0.1:{port}/llm-from-zero/"
    cfg=dict(base=base,mode=mode,work=work.resolve().as_posix(),pages=targets)
    runner=work/(mode+"-keyboard.js")
    runner.write_text(script.read_text("utf8").replace("__CONFIG__",json.dumps(cfg)),"utf8")
    result=exercise(cli,runner)
    write(work/(mode+"-keyboard.json"),result)
    assert not result["errors"],result["errors"][:4]
    visits=result["visits"]
    assert len(visits)==10
    for i,v in enumerate(visits):
        expect=plan["changed"][i%5]
        assert v["width"]==(320 if i<5 else 1280) and v["id"]==expect["id"]
        assert v["dark"]==(i<5) and v["screen"]<=v["width"]+1,v
        assert all(v[k] for k in ("visible","reachesEnd","keyboard","inPage","hit","copied")),v
        assert v["sha"]==expect["now"] and v["bytes"]==expect["length"] and v["trailing"]==expect["final_lf"],v
        v["screenshot"]=digest(work/v["name"])
    record=dict(commit=plan["baseline"],mode=mode,stamp=digest(stamp),local_only=True,port=port,
                files={p.name:digest(p) for p in [script,Path(__file__),HERE/"kimi-sparse.py"]},**result)
    write(HERE/("code-review-keyboard-"+mode+".json"),record)
    print(mode,len(visits),[(v["id"],v["opacity"],v["outline"]) for v in visits[:5]])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    run(Path(sys.argv[1]),sys.argv[2],int(sys.argv[3]),sys.argv[4])
