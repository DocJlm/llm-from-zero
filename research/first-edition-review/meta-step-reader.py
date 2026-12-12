"""Test the actual UI and both HTTP downloads against exact Python fractions."""
from fractions import Fraction as Q
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read, write

STEM = "meta-step"
SCRIPT = HERE / "meta-step-reader.js"
LAB = Path("labs/201-meta-step")
ZIP = Path("labs/meta-step/meta-step.zip")
PAGES = ["labs/meta-step", "papers/maml", "course/15-applications/organizing-prompts", "labs/gpt-early"]


def receipt(tag):
    return HERE / f"{STEM}-{tag}.json"


def check_copy(saved, work):
    assert digest(saved) == digest(ROOT / "docs/public" / ZIP)
    targets = [(LAB / p).as_posix() for p in ["README.md", "meta_step.py", "test_meta_step.py", "observed.json"]]
    with TemporaryDirectory(dir=work) as tmp:
        dest = Path(tmp)
        with ZipFile(saved) as z:
            assert sorted(z.namelist()) == sorted(targets) and z.testzip() is None
            for name in targets:
                raw = z.read(name)
                assert raw == (ROOT / name).read_bytes()
                (dest / name).parent.mkdir(exist_ok=True, parents=True)
                (dest / name).write_bytes(raw)
        def run(*args, fail=False):
            proc = subprocess.run([sys.executable, "-B", "-S", "-X", "utf8", *args],
                                  cwd=dest, capture_output=True, timeout=25)
            if fail:
                assert proc.returncode and b"Mismatch" in proc.stderr
                return proc.returncode
            assert not proc.returncode, proc.stderr
            return proc.stdout, proc.stderr
        program = LAB / "meta_step.py"
        path = dest / LAB / "observed.json"
        raw = path.read_bytes()
        for _ in range(2):
            assert run(program)[0] == raw
            assert b"OK: 20" in run(program, "--check")[0]
        assert b"Ran 5 tests" in run("-m", "unittest", "discover", "-s", LAB)[1]
        cases = json.loads(raw)
        for case in cases["grid"]:
            a, n = case["alpha"], case["steps"]
            cli = run(program, "--alpha", str(float(Q(a))), "--steps", str(n))
            assert dict(json.loads(cli[0]), alpha=a, steps=n) == case
        bad = raw.replace(b'"3/25"', b'"4/25"', 1)
        assert raw != bad
        path.write_bytes(bad)
        status = run(program, "--check", fail=True)
        return dict(sha256=digest(saved), members=targets, python=sys.version.split()[0], fresh_runs=2,
                    selections=len(cases["grid"]), tests=5, replay=sha256(raw).hexdigest(), altered_exit=status), cases


def verify(data, reference):
    assert not data["errors"], data["errors"]
    assert [v["width"] for v in data["visits"]] == [320, 390, 1280]
    for visit in data["visits"]:
        for k in ["into", "origin", "back", "earlier"]:
            row = visit[k]
            assert row["visible"] and row["focus"] and not row["overflow"], row
        for k, count in [("practice", 2), ("reading", 1)]:
            row = visit[k]
            assert not row["bad"] and row["math"] and not row["width"] and row["answers"] == count, row
            assert all(w >= s or style in ("auto", "scroll") for w, s, style in row["formulas"]), row
    assert len(data["cases"]) == 60
    expected = {(w, float(Q(s["alpha"])), s["steps"]): s for s in reference["grid"] for w in (320, 390, 1280)}
    def check(row, target):
        assert not row["overflow"] and not row["page"], row
        def equal(got, ref, tol=5.01e-9):
            assert abs(got - float(Q(ref))) <= tol, (got, ref, row)
        for key, tag in [("base", "adapted"), ("loss", "initial_loss"), ("slope", "slope")]:
            equal(row[key], target[tag])
        for i, key in enumerate(["full", "first"]):
            assert len(row["rows"][i]) == 4
            for value, tag in zip(row["rows"][i], ["gradient", "start", "adapted", "loss"]):
                equal(value, target[key][tag])
            equal(row["bars"][i], target[key]["adapted"], 1e-6)
    for row in data["cases"]:
        check(row, expected.pop((row["width"], row["alpha"], row["steps"])))
    assert not expected
    assert data["touch"][0] == data["touch"][2] and len(data["touch"]) == 3
    for row, alpha in zip(data["touch"], [.4, .25, .4]):
        assert row["dark"] and row["touch"], row
        check(row, next(s for s in reference["grid"] if float(Q(s["alpha"])) == alpha and s["steps"] == 1))


def visit(mode, cli, work, folder, port):
    assert mode in ["normal", "pages"]
    stamp = read(receipt("build"))
    site = f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/"
    page_hashes = {}
    for slug in PAGES:
        path = folder / "zh-cn" / (slug + ".html")
        with urlopen(site + slug, timeout=30) as r:
            assert r.read() == path.read_bytes()
        page_hashes[slug] = digest(path)
    cfg = dict(root=site, work=work.as_posix(), mode=mode)
    def ui(script, config):
        fn = work / f"{script.stem}-{mode}.js"
        fn.write_text(script.read_text("utf8").replace("__CONFIG__", json.dumps(config)), encoding="utf8")
        return import_module("kimi-sparse").exercise(cli, fn)
    data = ui(SCRIPT, cfg)
    write(work / f"trace-{mode}.json", data)
    package, reference = check_copy(work / (mode + ".zip"), work)
    verify(data, reference)
    plan = read(receipt("search-cases"))["targets"][-4:]
    searches = [[r["query"], r["target"].removeprefix("/llm-from-zero/zh-cn/")] for r in plan]
    target = work / ("dialog-" + mode)
    target.mkdir(exist_ok=True)
    script = HERE / "han-titles.js"
    result = ui(script, dict(root=site, work=target.as_posix(), checks=searches))
    assert not result["errors"] and len(result["cases"]) == 12
    assert all(r["page"] == r["width"] and r["focused"] and r["visible"] for r in result["cases"])
    screens = [work / f"{mode}-{w}.png" for w in (320, 390, 1280, "touch")] + list(target.glob("*.png"))
    data.update(commit=stamp["commit"], port=port, pages=page_hashes, package=package, checker=digest(SCRIPT),
                search=result, search_script=digest(script), driver=digest(Path(__file__)),
                screens={p.relative_to(work).as_posix(): digest(p) for p in screens})
    write(receipt("reader-" + mode), data)
    print(mode, len(data["cases"]), package, flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    visit(sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]), int(sys.argv[5]))
