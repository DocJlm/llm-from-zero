"""Wheel to the rightmost table column, then tap the exercise twice in an emulated narrow viewport."""
from importlib import import_module
import json
from pathlib import Path
import sys
from part17_reader_zip import HERE, digest, read, write


def check(mode, work, cli):
    port = {"normal":4315,"pages":4316}[mode]
    script = HERE/"gate-restart-small.js"
    cfg = dict(root=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/",work=work.as_posix(),mode=mode)
    js = work/f"small-{mode}.js"
    js.write_text(script.read_text("utf8").replace("__CONFIG__",json.dumps(cfg)),encoding="utf8")
    data = import_module("kimi-sparse").exercise(cli,js)
    write(work/f"small-{mode}.json",data)
    assert data["answer"] and data["closed"] and not data["errors"],data
    first,end=data["first"],data["end"]
    assert first["left"]==0 and not first["overflow"] and not end["overflow"]
    assert end["dark"] and end["coarse"]
    assert abs(end["left"] + end["seen"] - end["fullWidth"])<=1,end
    assert all(x["visible"] for x in end["last"]),end
    assert [x["text"] for x in end["last"]] == ["关机前能看到吗","能","能","不能","不能"]
    data.update(driver=digest(Path(__file__)),checker=digest(script),port=port,
                screenshot=digest(work/data["shot"]),commit=read(HERE/"gate-restart-build.json")["commit"])
    write(HERE/f"gate-restart-small-{mode}.json",data)
    print(mode,end)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    check(sys.argv[1],Path(sys.argv[2]),sys.argv[3])
