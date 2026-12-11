"""Recheck the narrow-screen answer against both local builds and the delivered ZIP."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from importlib import import_module
from zipfile import ZipFile
from pathlib import Path
import json
import sys

from part17_reader_zip import HERE, ROOT, read, write, digest

cases = import_module("one-short-cases")
stage = import_module("joint-evidence-stage")
stage.STEM = "rate-lines"
stage.RECEIPT = HERE/"rate-lines-stage.json"
work = stage.rehearsal_root()


def inputs():
    build = read(HERE/"rate-lines-build.json")
    tests = read(HERE/"rate-lines-test.json")
    assert tests["commit"] == build["commit"]
    assert not any(tests[k] for k in ("exit", "fail", "skipped", "cancelled", "todo"))
    assert build["exit"] == 0 and tests["pass"] == tests["tests"] == 618
    changed = stage.git("diff", "--name-only", cases.NEW, build["commit"], "--", "labs", *stage.base.INPUTS)
    assert changed == cases.INSTRUCTIONS, changed
    old, new = [cases.normalize(cases.blob(c, cases.INSTRUCTIONS)) for c in (cases.NEW, build["commit"])]
    # The only changes are between the example command and the next heading.
    for subset in [lambda t:t.split("先记下 `accuracy`",1)[0], lambda t:t.split("## 故意给它",1)[1]]:
        assert subset(old) == subset(new)
    assert new == (ROOT/cases.INSTRUCTIONS).read_text("utf8")
    assert "差一道，记 **0 次**" in new and "刚够八成，记 **1 次**" in new
    assert read(HERE/"one-short-before.json")["checker"] == digest(HERE/"one-short-before.js")
    return build["commit"]


def check(mode, rev):
    folder = work/"normal"
    if mode == "staged":
        folder, = work.glob("pages-*")
        bundle_info = stage.verify(folder)
        assert bundle_info["commit"] == rev and not bundle_info["uploaded"]
        assert bundle_info["trees"]["release"] == read(HERE/"one-short-stage.json")["trees"]["release"]
        folder /= "pages"
    pages = import_module("production-links-20261209")
    pages.DIST = folder
    links = pages.check()
    links["build"] = rev
    earlier = read(HERE/"one-short-ordinary-static.json")
    assert links == dict(earlier["links"], build=rev)
    entries = import_module("exercise-entries").audit(folder)
    assert entries["content_sha256"] != earlier["panels"]["content_sha256"]
    assert entries == dict(earlier["panels"], content_sha256=entries["content_sha256"])
    public = folder/cases.ARCHIVE.removeprefix("docs/public/")
    assert digest(public) == digest(ROOT/cases.ARCHIVE) == earlier["bundle"]
    assets = import_module("shelf-edition-assets").audit(folder, read(pages.CATALOG))
    per_page = assets.pop("pages")
    before = read(HERE/"han-titles-staged.json")["assets"]
    before["counts"]["formulas"] += 1
    assert assets == before and len(per_page) == links["page_count"]
    ordered = json.dumps(per_page, sort_keys=True, separators=(",", ":")).encode()
    result = dict(links=links, panels=entries, bundle=digest(public), assets=assets,
                  math_and_image_order=sha256(ordered).hexdigest())
    if mode == "staged":
        assert read(HERE/"rate-lines-ordinary-static.json") == result
    write(HERE/f"rate-lines-{mode}-static.json", result)
    print(links["page_count"], links["body_local_links"], entries["content_sha256"])


def splits(path):
    reference = HERE/"record-weights-cases.json"
    fixed = read(reference)
    assert digest(path) == read(cases.REPLAY)["sha256"]
    with ZipFile(path) as z:
        data = z.read("first-four-labs/labs/04-practice-audit/data/practice.jsonl")
        program = z.read("first-four-labs/" + cases.LIB)
    assert program == cases.blob(cases.NEW, cases.LIB)
    rows = [json.loads(r) for r in data.splitlines()]
    helpers = {}
    exec(compile(program, cases.LIB, "exec"), helpers)
    states = []
    for i, original in enumerate(rows):
        n, c = original["question_count"], original["correct"]
        for k in range(1, n):
            for x in range(k + 1):
                if not 0 <= c - x <= n - k:
                    continue
                data = rows[:i] + [dict(original, id="a", correct=x, question_count=k),
                                   dict(original, id="b", correct=c-x, question_count=n-k)] + rows[i+1:]
                got = helpers["summarize"](data)
                met = sum(5*r["correct"] >= 4*r["question_count"] for r in data)
                assert got == dict(total_correct=28, total_questions=40, record_count=5, met_count=met, accuracy=0.7)
                mean = sum(Fraction(r["correct"], r["question_count"]) for r in data)/5
                states.append([i, k, x, c-x, n-k, met, str(mean)])
    assert states == fixed["splits"] and len(states) == 110
    return dict(history=digest(reference), states=len(states), met=dict(Counter(str(s[5]) for s in states)))


def browser(mode, rev, port, cli):
    directory = work/("read-"+mode)
    directory.mkdir(exist_ok=True)
    source = HERE/"rate-lines.js"
    tmp = ROOT/"tmp"/("rate-lines-"+mode+"-reader.js")
    config = dict(root=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/", dir=directory.as_posix())
    config["splits"] = read(HERE/"record-weights-cases.json")["splits"]
    tmp.write_bytes(source.read_text("utf8").replace("__CONFIG__",json.dumps(config)).encode())
    result = import_module("kimi-sparse").exercise(cli, tmp)
    assert not result["errors"], result["errors"]
    assert [r["width"] for r in result["results"]] == [320,390,1280]
    assert result["results"][1]["download"].endswith("/labs/first-four-labs/first-four-labs.zip")
    played = cases.replay(directory/"first-four-labs.zip")
    assert played == read(HERE/"one-short-cases.json")["current_archive"]
    result["splits"] = splits(directory/"first-four-labs.zip")
    assert result["results"][1]["states"] == result["splits"]["states"]
    if mode == "staged":
        assert result["results"] == read(HERE/"rate-lines-ordinary-reader.json")["results"]
    result.update(build=rev, script=digest(source), runner=digest(Path(__file__)), download=played,
                  images={str(w):digest(directory/f"answer-{w}.png") for w in (320,390,1280)})
    write(HERE/f"rate-lines-{mode}-reader.json", result)
    print(mode, result["results"][0]["labLayout"], played["lab_04_passed"])


if __name__ == "__main__":
    if not __debug__ or sys.argv[1] not in ("ordinary","staged"):
        raise ValueError("run in normal mode with ordinary or staged")
    commit = inputs()
    if len(sys.argv) == 2:
        check(sys.argv[1], commit)
    else:
        browser(sys.argv[1], commit, int(sys.argv[2]), sys.argv[3])
