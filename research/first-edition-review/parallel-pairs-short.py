"""Run the short-viewport checks against a localhost lesson."""
from importlib import import_module
import json
from pathlib import Path
import sys

from part17_reader_zip import HERE, read, write, digest


def run(mode, port, work, cli):
    assert mode in ("normal", "pages")
    path = HERE / "parallel-pairs-short.js"
    runner = work / (mode + "-small.js")
    cfg = dict(site=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/", work=work.as_posix(), mode=mode)
    runner.write_text(path.read_text("utf8").replace("__CONFIG__", json.dumps(cfg)), encoding="utf8")
    data = import_module("kimi-sparse").exercise(cli, runner)
    data["screens"] = {r["shot"]: digest(work/r["shot"]) for k in data["checks"] for r in k["events"] if r["shot"]}
    data["checker"] = digest(path)
    data["commit"] = read(HERE/"parallel-pairs-build.json")["commit"]
    write(work/("small-"+mode+".json"), data)
    import_module("parallel-pairs-verify").short_screen(work, mode, data["commit"])
    print(mode, len(data["screens"]), len(data["checks"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    run(sys.argv[1], int(sys.argv[2]), Path(sys.argv[3]), sys.argv[4])
