"""Block a component response during navigation, then release it before or after reader input."""
from importlib import import_module
from pathlib import Path
import json
import sys

from part17_reader_zip import ROOT, HERE, read, write, digest

TEMPLATE = HERE / "heading-return-delay.js"
LINKS = HERE / "study-routes-passages.json"


def verify(cli, port, mode):
    original = mode == "before"
    assert mode in ("before", "ordinary", "staged")
    name = "study-routes" if original else "heading-return"
    jobs = []
    tests = {"另一张尺寸表":["RuleRevisionLab","[data-rule-revision]"],
             "结束和截断的实验":["ActionCreditLab","[data-action-credit]"]}
    for r in read(LINKS)["passages"]:
        for label, target, heading in r["links"]:
            if label in tests:
                jobs.append([r["slug"], label, target, heading, *tests[label]])
    assert len(jobs) == 2
    data = dict(root=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/", jobs=jobs)
    script = ROOT / "tmp" / ("anchor-late-" + mode + ".js")
    content = TEMPLATE.read_text("utf8").strip().replace("__CONFIG__",json.dumps(data,ensure_ascii=False,separators=(",",":")))
    if cli == "--replay-first":
        assert original and script.read_text("utf8").strip() == content
        result = read(script.with_suffix(".json"))
    else:
        script.write_text(content, encoding="utf8")
        result = import_module("kimi-sparse").exercise(cli,script)
    assert not result["errors"] and len(result["cases"]) == 6
    assert {(c["label"],c["action"]) for c in result["cases"]} == {
        (label, action) for label in tests for action in ["wait","wheel","keyboard"]}
    for case in result["cases"]:
        start, before, after = [case[k] for k in ("initial","before","after")]
        assert case["delayed"] == 1 and start["focused"] and start["visible"]
        assert not start["loaded"] and not before["loaded"] and after["loaded"]
        if case["action"] == "wait":
            assert abs(start["top"] - before["top"]) <= 1
            if original:
                assert not after["visible"] and after["top"] > 900
            else:
                assert after["visible"] and after["focused"] and abs(before["top"] - after["top"]) <= 5
        else:
            assert before["top"] < 0 and after["top"] < 0
    result.update(commit=read(HERE/(name+"-build.json"))["commit"], template=digest(TEMPLATE),
                  checker=digest(Path(__file__)), port=port, mode=mode)
    write(HERE/("heading-return-"+mode+"-delay.json"), result)
    print(mode, "delayed", [(v["action"],v["after"]["top"]) for v in result["cases"]], flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    verify(sys.argv[1], 4272 if sys.argv[2]=="before" else 4273, sys.argv[2])
