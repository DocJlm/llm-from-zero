"""Verify the local Pages package and repeat the original-title directory exercise there."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

stage = import_module("joint-evidence-stage")
stage.STEM = "paper-titles"
stage.RECEIPT = HERE / "paper-titles-stage.json"
review = import_module("joint-evidence-rehearsal")
directory = import_module("paper-titles")
assert review.stem == stage.STEM


def exercise(cli, receipt):
    normal = read(HERE / "paper-titles-render.json")
    assert normal["commit"] == receipt["regular"]
    script = HERE / "paper-titles.js"
    with TemporaryDirectory() as temp:
        probe = Path(temp) / script.name
        template = script.read_text("utf8")
        regular = "http://127.0.0.1:4267/"
        assert template.count(regular) == 1
        probe.write_text(template.replace(regular, "http://127.0.0.1:4268/"), encoding="utf8")
        result = directory.exercise(cli, probe)
    entries = result["runs"][0].pop("entries")
    catalog = [row for row in read(review.review.prod.CATALOG) if row["kind"] == "paper"]
    urls = sorted((r["slug"].split("/")[-1], r["originalTitle"], r["originalUrl"]) for r in catalog)
    assert sorted((r["chapter"], r["title"], r["href"]) for r in entries) == urls
    assert result == normal["browser"] and len(entries) == normal["browser_directory_links"]
    return dict(commit=receipt["commit"], manifest=receipt["manifest_sha256"],
                source_sha256=digest(script), browser=result, full_directory_links=len(entries))


def main():
    assert __debug__
    if len(sys.argv) == 1:
        stage.build()
        return
    cli, folder, mode = sys.argv[1:]
    work = Path(folder).resolve(strict=True)
    receipt = stage.verify(work)
    if mode in ("files", "ui", "exercise", "checks"):
        checks = {"files": lambda: review.files(work, receipt),
                  "ui": lambda: review.probes.browser(receipt),
                  "exercise": lambda: exercise(cli, receipt)}
        for name in (checks if mode == "checks" else (mode,)):
            write(HERE / ("paper-titles-" + name + ".json"), checks[name]())
            print(name, flush=True)
        return
    assert mode == "summary"
    result = review.summary(work, receipt)
    proof = HERE / "paper-titles-exercise.json"
    data = read(proof)
    assert data["commit"] == receipt["commit"] and data["manifest"] == receipt["manifest_sha256"]
    assert data["source_sha256"] == digest(HERE / "paper-titles.js")
    assert data["browser"] == read(HERE / "paper-titles-render.json")["browser"]
    result["directory_links"] = data["full_directory_links"]
    result["directory_widths"] = [run["width"] for run in data["browser"]["runs"]]
    assert result["directory_links"] == 131 and result["directory_widths"] == [320, 390, 1280]
    for path in (proof, Path(__file__), HERE / "paper-titles.js", HERE / "paper-titles.py"):
        result["evidence"][path.relative_to(ROOT).as_posix()] = digest(path)
    write(HERE / ("paper-titles-" + mode + ".json"), result)
    print(mode, result.get("documents"), result.get("queries"), result.get("directory_links"))


if __name__ == "__main__":
    main()
