"""Verify section links from the live search component against both frozen site builds."""
from importlib import import_module
import json
from pathlib import Path
import sys
from urllib.request import urlopen

from part17_reader_zip import HERE, ROOT, digest, read, write

BASE = "search-headings-"
PLAN = HERE / (BASE + "titles.json")
SCRIPT = HERE / (BASE + "reader.js")


def verify(data, plan):
    assert not data["errors"], data["errors"]
    assert len(plan) == 20 and len(data["cases"]) == 40
    expected = {(width, i) for width in [320, 1440] for i in range(len(plan))}
    for case in data["cases"]:
        i, width = case["i"], case["width"]
        expected.remove((width, i))
        row = plan[i]
        result, state = case["result"], case["state"]
        assert row["query"] == case["query"] and result["target"] == row["target"], case
        assert result["text"] == row["title"] and result["label"] == result["path"], case
        assert state["visible"] and state["focused"] and not state["overflow"] and not result["width"], case
        assert not state["bad"] and state["math"] == state["mathml"], case
        if width == 1440:
            assert state["outline"] == row["title"], case
        if row["math"]:
            assert state["permalink"] == "定位到“" + row["title"] + "”", case
            assert state["math"] == len(state["aliases"]) > 0, case
            assert all(s in row["title"] and rects == 0 for s, rects in state["aliases"]), case
    assert not expected


def run(mode, cli, work, folder, port):
    stamp = read(HERE / (BASE + ("build" if mode == "normal" else "stage") + ".json"))
    origin = f"http://127.0.0.1:{port}"
    plan = read(PLAN)
    paths = sorted({row["target"].split("#")[0].removeprefix("/llm-from-zero/") for row in plan})
    attachments = ["labs/104-audio/ORIGIN.md", "labs/159-belief-query/contract.md",
                   "labs/159-belief-query/training-design.md"]
    http = {}
    for path in paths + attachments:
        rel = path if path in attachments else path + ".html"
        with urlopen(origin + "/llm-from-zero/" + path, timeout=30) as response:
            assert response.status == 200 and response.read() == (folder / rel).read_bytes()
        http[path] = digest(folder / rel)
        if path in attachments:
            assert http[path] == digest(ROOT / "docs/public" / path)
    cfg = dict(work=work.as_posix(), mode=mode, targets=plan, origin=origin)
    runner = work / f"{BASE}{mode}.js"
    runner.write_text(SCRIPT.read_text("utf8").replace("__CONFIG__", json.dumps(cfg)), "utf8")
    data = import_module("kimi-sparse").exercise(cli, runner)
    write(work / f"{BASE}{mode}.json", data)
    verify(data, plan)
    shots = {p.name:digest(p) for p in work.glob(f"{mode}-*-*.png")}
    assert len(shots) == 10
    data.update(commit=stamp["commit"], plan=digest(PLAN), port=port, paths=http, checker=digest(Path(__file__)),
                driver=digest(SCRIPT), shots=shots)
    write(HERE / f"{BASE}reader-{mode}.json", data)
    print(mode, len(data["cases"]), "keyboard arrivals", len(paths), "pages", len(attachments), "attachments")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    run(sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]), int(sys.argv[5]))
