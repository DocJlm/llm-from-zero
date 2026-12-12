"""Resolve async lab content separately from the first pager snapshot."""
from importlib import import_module
import json
from pathlib import Path
import sys

from part17_reader_zip import HERE, digest, read, write


def run(way, cli, work):
    port = {"normal":4313, "pages":4314}[way]
    root = f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/"
    lessons = {p["order"]:p["slug"] for p in import_module("course-pass").course()}
    plans = [("next",360,1611,range(1612,1616)),("prev",1280,1616,range(1615,1611,-1))]
    walks = [dict(width=w,direction=d,start=lessons[begin],
                  steps=[dict(order=i,slug=lessons[i]) for i in hits]) for d,w,begin,hits in plans]
    tag = "course-pass-settled-"+way
    script = HERE / "course-pass-settled.js"
    runner = work/(tag+".js")
    cfg = dict(root=root,walks=walks)
    runner.write_text(script.read_text("utf8").replace("__CONFIG__",json.dumps(cfg)),encoding="utf8")
    trace = import_module("kimi-sparse").exercise(cli,runner)
    write(work/(tag+".json"),trace)
    assert not trace["errors"] and len(trace["checks"]) == 8
    for r in trace["checks"]:
        print(way,r["width"],r["order"],r["before"],r["after"],flush=True)
        assert r["before"] == r["after"] == [len(r["pics"]),len(r["titles"])]
        assert all(w*h>0 for p,w,h in r["pics"])
        assert not r["mathErrors"] and not r["overflow"]
    trace.update(commit=read(HERE/"parallel-pairs-stage.json")["commit"],port=port,
                 checker=digest(script),driver=digest(Path(__file__)))
    write(HERE/(tag+".json"),trace)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    run(sys.argv[1],sys.argv[2],Path(sys.argv[3]))
