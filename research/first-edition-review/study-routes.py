"""Compare direct reading routes in two local production outputs."""
from importlib import import_module
import json
import sys

from part17_reader_zip import ROOT, HERE, read, write, digest

NAME = "study-routes"
PORT = 4272
links = import_module("study-routes-links")
previous = import_module("record-weights")
previous.NAME = NAME
stage = previous.stage
stage.STEM = NAME
stage.RECEIPT = HERE / (NAME + "-stage.json")
# One live starting point in each kind, including both Chinese and ASCII fragments.
SAMPLES = ["OLMo 的平移例子", "按文档切分的枚举", "拆分记录的对照", "光标处的分词例子",
           "同一问题的两次对照", "提前选块的时间线"]


def sources(folder, mode):
    links.inspect(folder, mode)
    return previous.sources(folder, mode)


def ordinary():
    receipt = read(HERE / (NAME + "-build.json"))
    assert receipt["commit"] == links.EDIT
    links.inspect(previous.NORMAL, "ordinary")
    previous.ordinary()
    proof = read(HERE / (NAME + "-routes.json"))
    assert proof["edges"] == read(links.AFTER)["edges"]
    assert all(len(path) == 2 for slug, path in proof["paths"].items()
               if slug.startswith(("labs/", "models/", "papers/")))


def browser(cli, port, mode):
    work = ROOT / "tmp" / (NAME + "-" + mode + "-reader")
    work.mkdir(exist_ok=True)
    cases = read(links.AFTER)["passages"]
    samples = []
    for name in SAMPLES:
        match, = [[r["slug"], *l] for r in cases for l in r["links"] if l[0] == name]
        samples.append(match)
    assert {s[0].split("/")[0] for s in samples} == {"course", "models", "papers", "labs"}
    root = f"http://127.0.0.1:{port}/llm-from-zero/zh-cn"
    groups = {}
    for r in cases:
        groups.setdefault(r["slug"], []).append(r["links"])
    config = dict(root=root, work=work.as_posix(), groups=groups, samples=samples)
    runner = import_module("kimi-sparse").exercise
    for task in ("browser", "positions"):
        positions = task == "positions"
        template = HERE / ("factuality-units-positions.js" if positions else "study-routes.js")
        data = dict(root=root, slugs=[s[0] for s in samples[:4]]) if positions else config
        script = work / template.name
        script.write_text(template.read_text("utf8").replace("__CONFIG__", json.dumps(data)), encoding="utf8")
        result = runner(cli, script)
        assert not result["errors"], result["errors"]
        result.update(script=digest(template), commit=read(HERE / (NAME + "-build.json"))["commit"])
        if positions:
            assert len(result["cases"]) == 8 and all(c["removed"] and len(c["checks"]) == 2 for c in result["cases"])
            keys = ("width", "slug", "ordinal", "excerpt", "heading")
        else:
            assert result["layout"]["paragraphs"] == 140 and result["layout"]["links"] == 208
            assert len(result["cases"]) == 3 * len(samples)
            assert all(row["back"] and row["visible"] for row in result["cases"])
            keys = ("width", "slug", "label", "target", "fragment", "action", "title")
            result["screenshots"] = {str(w): digest(work / f"jump-{w}.png") for w in [320, 390, 1280]}
        if mode == "staged":
            baseline = read(HERE / f"{NAME}-ordinary-{task}.json")
            assert result.get("layout") == baseline.get("layout")
            for a, b in zip(result["cases"], baseline["cases"], strict=True):
                assert all(a[key] == b[key] for key in keys)
        write(HERE / f"{NAME}-{mode}-{task}.json", result)
        print(mode, task, len(result["cases"]), result.get("layout"), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    if sys.argv[1:] == ["ordinary"]:
        ordinary()
    elif sys.argv[1:] == ["stage"]:
        stage.build()
    elif len(sys.argv) == 3 and sys.argv[1] == "browser":
        browser(sys.argv[2], PORT, "ordinary")
    else:
        raise ValueError(sys.argv[1:])
