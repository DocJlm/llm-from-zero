"""Review the exposed lesson, exercise, links and downloaded archive on both local sites."""
from importlib import import_module
import json
from pathlib import Path
import sys

from part17_reader_zip import HERE, ROOT, write, read, digest

cases = import_module("one-short-cases")
stage = import_module("joint-evidence-stage")
stage.STEM = "one-short"
stage.RECEIPT = HERE/"one-short-stage.json"
WORK = stage.rehearsal_root()
CLI = HERE/"one-short.js"


def static(mode):
    folder = WORK/"normal"
    if mode == "staged":
        folder, = WORK.glob("pages-*")
        assert stage.verify(folder)["commit"] == cases.NEW
        folder /= "pages"
    baseline = read(HERE/"han-titles-links.json")
    current = import_module("production-links-20261209")
    current.DIST = folder
    check = current.check()
    check["build"] = cases.NEW
    assert not check["unresolved_body_targets"] and not check["mismatches"], check.get("unresolved_body_targets", [])[:4]
    assert check["page_count"] == baseline["page_count"] == 546
    # Two cross-page links plus the heading's own permalink.
    assert check["body_local_links"] == baseline["body_local_links"] + 3
    assert check["local_fragments"] == baseline["local_fragments"] + 3
    assert check["checked"]["source_entries"] == baseline["checked"]["source_entries"] + 2
    assert check["kinds"] == baseline["kinds"]
    entries = import_module("exercise-entries").audit(folder)
    previous = read(HERE/"han-titles-entries.json")
    for kind in ("course", "lab"):
        assert entries["categories"][kind]["authored"] == previous["categories"][kind]["authored"] + 1
    assert entries["without_panels"] == previous["without_panels"]
    page = (folder/"zh-cn/labs/practice-audit.html").read_text("utf8")
    assert 'id="one-short"' in page and 'href="#one-short"' in page and "79999999999999999" in page
    lesson = (folder/"zh-cn/course/02-computer-python/functions-and-dictionaries.html").read_text("utf8")
    assert '/labs/practice-audit#one-short"' in lesson
    assert '/functions-and-dictionaries#把功能保存为-practice-tools-py"' in page
    assert "/llm-from-zero/labs/first-four-labs/first-four-labs.zip" in page
    zip_path = folder/cases.ARCHIVE.removeprefix("docs/public/")
    assert digest(zip_path) == digest(ROOT / cases.ARCHIVE)
    report = dict(links=check, panels=entries, bundle=digest(zip_path))
    if mode == "staged":
        assert report == read(HERE/"one-short-ordinary-static.json")
    write(HERE/f"one-short-{mode}-static.json", report)
    print(check["body_local_links"], check["local_fragments"], entries["categories"])


def browser(mode, port, cli):
    work = WORK/("read-" + mode)
    work.mkdir(exist_ok=True)
    args = dict(root=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/", dir=work.as_posix())
    rendered = ROOT/"tmp"/("one-short-"+mode+"-reader.js")
    rendered.write_bytes(CLI.read_text("utf8").replace("__CONFIG__", json.dumps(args)).encode())
    result = import_module("kimi-sparse").exercise(cli, rendered)
    assert not result["errors"], result["errors"]
    assert [r["width"] for r in result["results"]] == [320, 390, 1280]
    assert result["results"][1]["download"].endswith("/labs/first-four-labs/first-four-labs.zip")
    played = cases.replay(work/"first-four-labs.zip")
    assert played == read(HERE/"one-short-cases.json")["current_archive"]
    if mode == "staged":
        assert result["results"] == read(HERE/"one-short-ordinary-reader.json")["results"]
    result.update(build=cases.NEW, script=digest(CLI), runner=digest(Path(__file__)),
                  download=played, images={str(w):digest(work/f"answer-{w}.png") for w in (320,390,1280)})
    write(HERE/f"one-short-{mode}-reader.json", result)
    print(mode, len(result["results"]), played)


if __name__ == "__main__":
    if not __debug__ or sys.argv[1] not in {"ordinary", "staged"}:
        raise ValueError("Use ordinary or staged in normal Python mode")
    assert read(HERE/"one-short-build.json")["commit"] == cases.NEW
    if len(sys.argv) == 2:
        static(sys.argv[1])
    else:
        browser(sys.argv[1], int(sys.argv[2]), sys.argv[3])
