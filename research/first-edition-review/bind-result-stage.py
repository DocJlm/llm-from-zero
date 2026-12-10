"""Run the same local rehearsal against the 1511 build, keeping prior receipts intact."""
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import ROOT, HERE, digest, read, write


def main():
    assert __debug__
    stage = import_module("joint-evidence-stage")
    stage.STEM = "bind-result"
    stage.RECEIPT = Path(__file__).with_suffix(".json")
    if len(sys.argv) == 1:
        stage.build()
        return
    assert len(sys.argv) in (2, 4)
    work = Path(sys.argv[-1] if len(sys.argv) == 2 else sys.argv[2]).resolve(strict=True)
    receipt = stage.verify(work)
    if len(sys.argv) == 2:
        print(receipt["trees"])
        return
    review = import_module("joint-evidence-rehearsal")
    assert review.stem == stage.STEM
    mode = sys.argv[3]
    if mode == "ui":
        result = review.probes.browser(receipt)
    elif mode == "files":
        result = review.files(work, receipt)
    else:
        assert mode == "summary"
        result = review.summary(work, receipt)
        book = HERE / "bind-result-workbook.json"
        probe = read(book)
        assert probe["commit"] == receipt["commit"] and probe["manifest"] == receipt["manifest_sha256"]
        assert digest(book.with_suffix(".js")) == probe["script"] and digest(book.with_suffix(".py")) == probe["driver"]
        meta = read(HERE/"part15-control-bundle.json")
        assert [(r["width"],r["theme"]) for r in probe["runs"]] == [(320,"dark"),(390,"light"),(1280,"light")]
        for r in probe["runs"]:
            assert not r["external"] and not r["errors"] and r["members"] == len(meta["members"])
            assert r["sha256"] == meta["sha256"]
        result["workbook"] = dict(sha256=meta["sha256"],members=len(meta["members"]),
                                  viewports=[r["width"] for r in probe["runs"]])
        for p in (Path(__file__),book,book.with_suffix(".py"),book.with_suffix(".js")):
            result["evidence"][p.relative_to(ROOT).as_posix()] = digest(p)
    write(HERE / (stage.STEM + "-" + mode + ".json"), result)
    print(mode, result.get("documents"), result.get("changed_top16"), result.get("math_spans"))


if __name__ == "__main__":
    main()
