"""Compare the two added folded answers and all previous fragment counts by slug."""
from importlib import import_module
from pathlib import Path
import json
import sys

from part17_reader_zip import HERE, ROOT, read, write, digest

book = import_module("span-marks")


def verify(cli, mode):
    assert mode in ("ordinary", "staged")
    port = 4268 if mode == "staged" else book.PORT
    baseline = HERE/"record-weights-ordinary-width.json"
    expected = read(baseline)
    ids = [row[0] for row in expected["layout"]["rows"]]
    assert len(ids) == len(set(ids)) == 538
    prior_count = expected["layout"]["rows"][ids.index(book.LABEL)]
    prior_count[1] += 2
    expected["layout"]["totals"][0]["count"] += 2
    data = dict(commit=read(book.report("build"))["commit"], source=digest(baseline),
                checker=digest(Path(__file__)), pages=len(ids), revised=prior_count)
    for tag,name in [("layout","layout"),("inline","math")]:
        tpl = HERE / f"record-weights-{name}.js"
        script = ROOT/"tmp"/f"span-marks-{mode}-{name}.js"
        config = dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/", ids=ids, css="")
        script.write_text(tpl.read_text("utf8").replace("__CONFIG__",json.dumps(config)), encoding="utf8")
        raw = import_module("kimi-sparse").exercise(cli, script)
        raw["checker"] = digest(tpl)
        assert raw == expected[tag], (tag,raw["totals"])
        del raw["rows"]
        data[tag] = raw
        print(mode,tag,raw["totals"],flush=True)
    if mode == "staged":
        assert data == read(book.report("ordinary-width"))
    write(book.report(mode+"-width"), data)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    verify(*sys.argv[1:])
