"""Use two specific paragraphs to test both return paths on the new site."""
from importlib import import_module
from pathlib import Path
import json
import sys

from part17_reader_zip import HERE, ROOT, write, read, digest


def check(mode, port, cli):
    build = read(HERE/"rate-lines-build.json")
    if mode == "staged":
        assert read(HERE/"rate-lines-stage.json")["regular"] == build["commit"]
    slugs = ["course/02-computer-python/functions-and-dictionaries", "labs/practice-audit"]
    query = dict(root=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn", slugs=slugs)
    base = HERE/"factuality-units-positions.js"
    source = base.read_text("utf8")
    locate = "ordinal=ps.indexOf(choices[Math.floor(choices.length*.55)])"
    assert source.count(locate) == 1
    match = "ordinal=ps.findIndex(n=>/^(先手算一次达标线|小林答对 8 道，总共 10 道)/.test(n.textContent.trim()))"
    script = ROOT/"tmp"/f"rate-lines-{mode}-positions.js"
    script.write_bytes(source.replace(locate, match).replace("__CONFIG__",json.dumps(query)).encode())
    result = import_module("kimi-sparse").exercise(cli, script)
    assert not result["errors"] and len(result["cases"]) == 4
    for row in result["cases"]:
        assert row["heading"] == ["把功能保存为-practice-tools-py","one-short"][slugs.index(row["slug"])]
        assert row["removed"] and len(row["checks"]) == 2
    result.update(build=build["commit"], template=digest(base), runner=digest(Path(__file__)))
    write(HERE/f"rate-lines-{mode}-positions.json", result)
    print(mode, max(c["delta"] for r in result["cases"] for c in r["checks"]))


if __name__ == "__main__":
    if not __debug__ or sys.argv[1] not in ("ordinary","staged"):
        raise ValueError("run in normal mode with ordinary or staged")
    check(*sys.argv[1:])
