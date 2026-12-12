"""Walk an entire course via the reader's actual previous and next links, with no skipped boundaries."""
from importlib import import_module
from pathlib import Path
import json
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

STEM = "course-pass"
JS = HERE / "course-pass.js"
CATALOG = ROOT / "docs/.vitepress/theme/data/catalog.json"


def course():
    result = sorted([p for p in read(CATALOG) if p["kind"] == "course"], key=lambda r:r["order"])
    assert len(result) == 180 and len({r["part"] for r in result}) == 17
    return result


def walk(work, cli, mode, direction):
    assert mode in ("normal", "pages") and direction in ("prev", "next")
    port = 4313 if mode == "normal" else 4314
    width = 360 if direction == "next" else 1280
    root = f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/"
    lessons = course()
    paths = ["course/", *(p["slug"] for p in lessons), "models/"]
    items = [dict(order=p["order"],slug=p["slug"],prev=root+paths[i],next=root+paths[i+2])
             for i,p in enumerate(lessons)]
    cfg = dict(root=root,items=items,width=width,direction=direction)
    tag = STEM + "-" + mode + "-" + direction
    runner = work / (tag+".js")
    runner.write_text(JS.read_text("utf8").replace("__CONFIG__", json.dumps(cfg)),encoding="utf8")
    trace = import_module("kimi-sparse").exercise(cli,runner)
    write(work/(tag+".json"),trace)
    expected = items if direction == "next" else items[::-1]
    assert [s["order"] for s in trace["steps"]] == [p["order"] for p in expected]
    issues = [s for s in trace["steps"] if s["overflow"] or s["formulaErrors"] or s["failed"] or s["clipped"]]
    print(mode,direction,trace["errors"][:3],len(issues),issues[:2],flush=True)
    assert not issues and not trace["errors"]
    trace.update(commit=read(HERE/"parallel-pairs-stage.json")["commit"],port=port,
                 checker=digest(JS), driver=digest(Path(__file__)), catalog=digest(CATALOG))
    write(HERE/(tag+".json"),trace)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    walk(Path(sys.argv[1]),*sys.argv[2:])
