"""Reopen both new pages via the keyboard after switching viewport and removing the favorite."""
from importlib import import_module
import json
from pathlib import Path
import sys
from urllib.request import urlopen

from part17_reader_zip import HERE, read, write, digest


def test(stage, cli, mode):
    ref = read(HERE / f"meta-step-reader-{mode}.json")
    root = f"http://127.0.0.1:{ref['port']}/llm-from-zero/zh-cn"
    folder = stage.parent / "normal" if mode == "normal" else stage / "pages"
    for slug in ("papers/maml", "labs/meta-step"):
        page = folder / "zh-cn" / (slug + ".html")
        assert digest(page) == ref["pages"][slug]
        with urlopen(root + "/" + slug, timeout=30) as response:
            assert response.read() == page.read_bytes()
    script = HERE / "meta-step-resume.js"
    path = stage.parent / f"resume-{mode}.js"
    path.write_text(script.read_text("utf8").replace("__CONFIG__", json.dumps(dict(root=root))), "utf8")
    data = import_module("kimi-sparse").exercise(cli, path)
    write(stage.parent / f"resume-{mode}.json", data)
    assert not data["errors"] and len(data["rows"]) == 4 and len(data["formulas"]) == 3
    for r in data["rows"]:
        assert r["tag"] == "P" and r["same"] and r["pressed"] == "true" and r["remaining"] == 0, r
        assert abs(r["fraction"] - .4) < .03 and max(r["offsets"]) <= 2 and not any(r["widths"]), r
        assert min(r["progress"]) > 0, r
    for f in data["formulas"]:
        assert not f["page"] and f["start"] == 0 and abs(f["limit"]-f["end"]) <= 1, f
        assert not f["limit"] or f["mode"] in ["auto", "scroll"]
    data.update(driver=digest(Path(__file__)), script=digest(script), commit=ref["commit"], port=ref["port"])
    write(HERE / f"meta-step-resume-{mode}.json", data)
    print(mode, data["formulas"], max(max(r["offsets"]) for r in data["rows"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    for key in ("normal", "pages"):
        test(Path(sys.argv[1]), sys.argv[2], key)
