"""Activate every inserted link with the keyboard on the ordinary preview."""
from importlib import import_module
import json
from pathlib import Path
from urllib.request import urlopen
import sys

from part17_reader_zip import ROOT, HERE, digest, read, write

routes = import_module("study-routes-links")
TEMPLATE = HERE / "study-routes-jumps.js"



def verify(cli, name, replay=False):
    original = name == "study-routes"
    assert name in ("study-routes", "heading-return") and (not replay or original)
    commit = read(HERE / (name + "-build.json"))["commit"]
    receipt = read(routes.AFTER)
    items = [[p["slug"], *link] for p in receipt["passages"] for link in p["links"]]
    assert len(items) == len({(a, b) for a, _, b, _ in items}) == 208
    work = ROOT / "tmp" / (name + "-keyboard")
    work.mkdir(exist_ok=True)
    root = f"http://127.0.0.1:{4272 if original else 4273}/llm-from-zero/zh-cn/"
    html = import_module("study-routes").previous.NORMAL
    for path in ("zh-cn/labs/code-hole.html","zh-cn/models/olmo-history.html"):
        with urlopen(root + path.removeprefix("zh-cn/").removesuffix(".html"), timeout=20) as page:
            assert page.read() == (html / path).read_bytes()
    opened, errors = [], []
    for j in range(0, len(items), 32):
        config = dict(root=root, jobs=items[j:j+32])
        run = work / f"jump-{j}.js"
        expected = TEMPLATE.read_text("utf8").replace("__CONFIG__", json.dumps(config))
        if replay:
            assert run.read_text("utf8") == expected
            block = read(run.with_suffix(".json"))
        else:
            run.write_text(expected, encoding="utf8")
            block = import_module("kimi-sparse").exercise(cli, run)
            write(run.with_suffix(".json"), block)
        opened.extend(block["opened"])
        errors.extend(block["errors"])
        print(j, len(opened), len(errors), flush=True)
    assert not errors, errors[:3]
    assert [[r["slug"],r["label"],r["target"],r["id"]] for r in opened] == items
    hidden = [r for r in opened if not r["exposed"] or not 0 <= r["y"] < r["bottom"] <= 900]
    assert all(r["title"] for r in opened)
    report = dict(commit=commit, hidden=hidden, passages=digest(routes.AFTER), checker=digest(Path(__file__)),
                  script=digest(TEMPLATE), width=320, height=900, action="Enter", theme="dark",
                  errors=errors, wider_pages=sorted({r["target"] for r in opened if r["width"] > 321}),
                  hits=[[r["y"],r["bottom"],r["width"],r["title"]] for r in opened])
    if not original:
        assert not hidden, hidden
    write(HERE / (name + "-jumps.json"), report)
    print("outside viewport", [(r["label"],r["y"]) for r in hidden])
    print("wider", report["wider_pages"])


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise RuntimeError("Run with assertions and a Playwright CLI path")
    verify(sys.argv[1], sys.argv[2], sys.argv[1] == "--replay-first")
