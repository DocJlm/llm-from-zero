"""Match the browser to the download and to binary issue labels on the pinned 500 tasks."""
from importlib import import_module
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from part17_reader_zip import ROOT, HERE, digest, read, write

STEM = "claude-repairs"
stage = import_module("smol-views").stage
stage.STEM = STEM
stage.RECEIPT = HERE / (STEM + "-stage.json")
LAB = "labs/165-repair-submissions/compare_verified.py"
PAIR_INDICES = [(2, 3), (1, 3), (0, 1), (0, 2), (0, 3), (1, 2)]
SCOPES = ["all", "omit", "fail", "long"]


def sources(folder, mode):
    return import_module("nemotron-width").sources(
        folder, mode, prior="3df72d84a22e53edb7e13cb8e194b4433480b811",
        stem=STEM, inherited=("nemotron-width", "history-state"),
        added_ids=("model-claude-repairs",), added_papers=("paper-swe-test-scope",),
        inherited_papers=(("dsa-reader", "paper-deepseek-v32"),))


def downloads(work, cases=None):
    with TemporaryDirectory() as temp:
        cwd, archive = import_module("probe-storage").unpack(work, Path(temp).resolve(), STEM, STEM)
        for f, checksum in read(HERE/(STEM+"-bundle.json"))["members"].items():
            if f != "START.txt":
                assert digest(ROOT/f) == checksum
        # Enforce offline replay on fresh files and prevent a cache repair during the negative test.
        guard = """import runpy, sys, urllib.request
def offline(*args, **kwargs):
    raise RuntimeError("unexpected download")
urllib.request.urlopen = offline
sys.argv.pop(0)
runpy.run_path(sys.argv[0], run_name="__main__")
"""
        def cli(args, standard=False, network=False, error=None):
            command = [sys.executable, "-I", "-B", "-X", "utf8"]
            if standard:
                command.append("-S")
            if not network:
                command.extend(["-c", guard])
            process = subprocess.run(command + [LAB, *args], cwd=cwd, capture_output=True, timeout=240)
            if error:
                assert process.returncode > 0 and error in process.stderr.decode(), process.stderr
                return
            assert process.returncode == 0, process.stderr
            return process.stdout.decode().splitlines()

        models = read(cwd/Path(LAB).with_name("verified-counts.json"))["models"]
        assert models == ["sonnet35", "sonnet37", "opus4", "sonnet4"]
        expected = []
        for idx, scope in product(range(6), SCOPES):
            i, j = PAIR_INDICES[idx]
            row = json.loads(cli(["--pair", models[i], models[j], "--scope", scope], standard=True)[0])
            expected.append(dict(pair=idx, scope=scope, **row))
        if cases is not None:
            assert expected == cases, [(a, b) for a, b in zip(expected, cases) if a != b]
        assert not (cwd/".references").exists()
        cli(["--recount"], error="FileNotFoundError")
        cli(["--pair", "opus4", "opus4"], standard=True, error="Choose two different submissions")
        first = cli(["--fetch"], network=True)
        assert first == cli(["--recount"]) and first[0] == "Verified 12 files, 24 comparisons and 2 issue records."
        assert json.loads(first[1]) == json.loads(cli([], standard=True)[0])
        cache = cwd/".references/claude-swe-20261211"
        inputs = {p.relative_to(cache).as_posix():digest(p) for p in cache.rglob("*") if p.is_file()}
        manifest = read(cwd/"research/manifests/claude-swe-20261211.json")
        assert inputs == {"verified-test.parquet":manifest["benchmark"]["sha256"],
                          **{i["path"]:i["sha256"] for i in manifest["artifacts"]}}
        bad = cache / next(i["path"] for i in manifest["artifacts"] if i["path"].endswith("/results.json"))
        bad.write_bytes(b"damaged copy")
        cli(["--recount"], error="ValueError: Unexpected bytes")
        assert bad.read_bytes() == b"damaged copy"
        return dict(archive=archive, comparisons=len(expected), offline_recount=True, inputs=inputs,
                    rejected=["no cache", "same submission", "corrupt results.json"],
                    test_scope=digest(cwd/"research/reading/swe-test-scope-20261211.json"))


def browser(cli, port, mode):
    work = ROOT / "tmp" / (STEM + "-" + mode + "-reader")
    work.mkdir(exist_ok=True)
    template = HERE / (STEM + ".js")
    config = dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/", work=work.as_posix())
    script = work / "run.js"
    script.write_text(template.read_text("utf8").replace("__CONFIG__", json.dumps(config)), "utf8")
    ui = import_module("kimi-sparse").exercise(cli, script)
    assert [r["width"] for r in ui["layouts"]] == [320, 390, 1280] and len(ui["routes"]) == 8
    ui["downloads"] = downloads(work, ui["cases"])
    ui["script"] = digest(template)
    ui["screenshots"] = {str(w): digest(work / f"pairs-{w}.png") for w in (320, 390, 1280)}
    if mode == "staged":
        ordinary = read(HERE / (STEM+"-ordinary-browser.json"))
        for field in ("script", "routes", "cases", "downloads"):
            assert ui[field] == ordinary[field]
    write(HERE / (STEM + "-" + mode + "-browser.json"), ui)
    print(mode, len(ui["cases"]), [(r["width"], r["after"] - r["before"]) for r in ui["layouts"]], flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    action = sys.argv[1]
    if action == "bind":
        import_module("smol-views").bind(STEM, STEM)
    elif action == "stage":
        stage.build()
    elif action == "browser":
        browser(sys.argv[2], int(sys.argv[3]), sys.argv[4])
    elif action == "sources":
        print(sources(Path(sys.argv[2]), sys.argv[3]))
    elif action == "replay":
        print(downloads(ROOT / "docs/public/labs/claude-repairs"))
    else:
        raise ValueError(action)
