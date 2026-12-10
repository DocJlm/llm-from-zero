"""Exercise the selected lessons on the local release layout and compare their ordinary build."""
from importlib import import_module
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from part17_reader_zip import HERE, ROOT, digest, read, write

STEM = "word-diversity"
if __name__ == "__main__" and sys.argv[1:2] == ["--reader-inputs"]:
    STEM = "reader-inputs"
    del sys.argv[1]
stage = import_module("joint-evidence-stage")
stage.STEM = STEM
stage.RECEIPT = HERE / (STEM + "-stage.json")
review = import_module("joint-evidence-rehearsal")
exercise = import_module("kimi-sparse").exercise


def lesson(cli, receipt):
    ordinary = read(HERE / (STEM + "-render.json"))
    assert receipt["regular"] == ordinary["commit"]
    source = HERE / (STEM + ".js")
    template = source.read_text("utf8")
    assert template.count("127.0.0.1:4267") == 1
    with TemporaryDirectory() as folder:
        probe = Path(folder) / source.name
        probe.write_text(template.replace("127.0.0.1:4267","127.0.0.1:4268"),encoding="utf8")
        ui = exercise(cli,probe)
    assert ui == ordinary["browser"]
    return dict(commit=receipt["commit"], manifest=receipt["manifest_sha256"], script=digest(source), browser=ui)


def main():
    assert __debug__
    if len(sys.argv)==1:
        stage.build()
        return
    cli, folder, mode = sys.argv[1:]
    work = Path(folder).resolve(strict=True)
    receipt = stage.verify(work)
    if mode == "checks":
        for suffix, check in [("files",lambda: review.files(work,receipt)),
                              ("ui",lambda: review.probes.browser(receipt)),
                              ("exercise",lambda: lesson(cli,receipt))]:
            write(HERE / (STEM+"-"+suffix+".json"),check())
            print(suffix,flush=True)
        return
    assert mode == "summary"
    result = review.summary(work,receipt)
    proof = HERE / (STEM + "-exercise.json")
    saved = read(proof)
    assert saved["commit"] == receipt["commit"] and saved["manifest"] == receipt["manifest_sha256"]
    assert saved["script"] == digest(HERE / (STEM + ".js"))
    assert saved["browser"] == read(HERE / (STEM+"-render.json"))["browser"]
    widths = [s["width"] for s in saved["browser"]["runs"]]
    key = "reader_input_widths" if STEM == "reader-inputs" else "sampling_widths"
    result[key] = widths
    runner = "ordered-records.py" if STEM == "reader-inputs" else STEM + ".py"
    for path in (proof,Path(__file__),HERE/(STEM+".js"),HERE/runner):
        result["evidence"][path.relative_to(ROOT).as_posix()]=digest(path)
    write(HERE / (STEM+"-summary.json"),result)
    print(result["queries"], widths, result["trees"]["pages"]["bytes"])


if __name__ == "__main__":
    main()
