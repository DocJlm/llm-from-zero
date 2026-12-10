"""Verify the printed thresholds and replay the original file exercise from a browser download."""
from ast import literal_eval
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read, write

STEM = "m4-cache"
previous = import_module("smol-views")
stage = previous.stage
stage.STEM = STEM
stage.RECEIPT = HERE / (STEM + "-stage.json")
PYTHON = [sys.executable, "-B", "-I", "-S", "-X", "utf8"]
LAB = Path("labs/196-lookahead-kv")


def replay(file, trace):
    manifest = read(HERE / (STEM + "-bundle.json"))
    assert digest(file) == manifest["sha256"] and file.stat().st_size == manifest["bytes"]
    with TemporaryDirectory() as temporary:
        directory = Path(temporary)
        with ZipFile(file) as archive:
            expected = {"lookahead-kv/" + n: h for n, h in manifest["members"].items()}
            names = archive.namelist()
            assert len(names) == len(expected) and set(names) == set(expected)
            assert archive.testzip() is None
            for name in names:
                assert (directory / name).resolve().is_relative_to(directory)
                assert sha256(archive.read(name)).hexdigest() == expected[name]
            archive.extractall(directory)
        book = directory / "lookahead-kv"
        actual = json.loads(subprocess.check_output(PYTHON + [str(LAB / "replay_pages.py"), "--json"], cwd=book))
        assert actual == trace == read(book / LAB / "trace.json")
        frozen = Path("research/reading/minimax-m4-pages-20261211.py")
        subprocess.run(PYTHON + [str(frozen)], cwd=book, check=True, capture_output=True)
        reference = read(book / frozen.with_suffix(".json"))
        assert reference == read(ROOT / frozen.with_suffix(".json"))
        counts = [len(run["calls"]) for run in actual["runs"]]
        assert counts == [r["reads"] for r in reference["runs"]]
        return dict(zip_sha256=digest(file), members=len(names), read_calls=counts,
                    bytes_read=[r["bytes"] for r in actual["runs"]], reference_digest=reference["reference_digest"],
                    clocks_checked=sum(len(s["clocks"]) for r in actual["runs"] for s in r["steps"]))


def browser(cli, port, mode):
    trace = read(ROOT / LAB / "trace.json")
    work = ROOT / "tmp" / (STEM + "-" + mode + "-reader")
    work.mkdir(exist_ok=True)
    template = HERE / (STEM + "-reader.js")
    config = dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/", work=work.as_posix(), trace=trace)
    script = work / "run.js"
    script.write_text(template.read_text(encoding="utf8").replace("__CONFIG__", json.dumps(config)), encoding="utf8")
    result = import_module("kimi-sparse").exercise(cli, script)
    code = result.pop("code")
    output = subprocess.check_output(PYTHON + ["-"], input=code.encode()).decode().splitlines()
    assert [list(literal_eval(line)) for line in output] == [trace["thresholds"][w]["ssd"] for w in ("20", "25")]
    assert not result["errors"] and result["widths"] == [dict(width=w, states=63) for w in (320,390,1280)]
    result.update(code_sha256=sha256(code.encode()).hexdigest(), rendered_output=output, script=digest(template),
                  screenshots={str(r["width"]):digest(work/f"cache-{r['width']}.png") for r in result["widths"]},
                  download=replay(work/"lookahead-kv.zip", trace))
    write(HERE / (STEM + "-" + mode + "-browser.json"), result)
    print(result["widths"], result["download"], flush=True)


def paper_directory(cli, port, mode):
    report = read(HERE / "paper-original-links-20261211.json")
    template = HERE / "paper-original-directory.js"
    work = ROOT / "tmp" / (STEM + "-" + mode + "-reader")
    work.mkdir(exist_ok=True)
    records = [dict(url=r["url"], papers=r["papers"]) for r in report["records"]]
    config = dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/", records=records)
    script = work / "directory.js"
    script.write_text(template.read_text(encoding="utf8").replace("__CONFIG__", json.dumps(config)), encoding="utf8")
    result = import_module("kimi-sparse").exercise(cli, script)
    result.update(script_sha256=digest(template), source_report=digest(HERE / "paper-original-links-20261211.json"))
    write(HERE / ("paper-original-" + mode + "-browser.json"), result)


def library(cli, port, mode):
    template = HERE / "topic-project-library.js"
    work = ROOT / "tmp" / (STEM + "-" + mode + "-reader")
    work.mkdir(exist_ok=True)
    script = work / "library.js"
    script.write_text(template.read_text(encoding="utf8").replace("127.0.0.1:4268", f"127.0.0.1:{port}"), encoding="utf8")
    result = import_module("kimi-sparse").exercise(cli, script)
    assert not result["errors"] and [r["width"] for r in result["checks"]] == [320,1280]
    result.update(template=digest(template), commit=read(HERE / (STEM + "-build.json"))["commit"])
    write(HERE / (STEM + "-" + mode + "-library.json"), result)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions.")
    action = sys.argv[1]
    if action == "bind":
        previous.bind(STEM, STEM)
    elif action == "stage":
        stage.build()
    elif action == "browser":
        browser(sys.argv[2], int(sys.argv[3]), sys.argv[4])
    elif action == "papers":
        paper_directory(sys.argv[2], int(sys.argv[3]), sys.argv[4])
    elif action == "library":
        library(sys.argv[2], int(sys.argv[3]), sys.argv[4])
    else:
        raise ValueError(action)
