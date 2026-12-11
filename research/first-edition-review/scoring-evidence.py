"""Reconcile both browser downloads with frozen logs, constructed inputs and the Lab53/54 fixtures."""
from importlib import import_module
from itertools import product
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

from part17_reader_zip import ROOT, HERE, digest, read, write

STEM = "scoring-evidence"
base = import_module("smol-views")
unpack = import_module("probe-storage").unpack
# The older review modules share a stage runner. Bind this review after importing them.
stage = base.stage
stage.STEM = STEM
stage.RECEIPT = HERE/(STEM+"-stage.json")
OLD = "f088625eb086e88ae4ae3ebb8b85802ead6c8c7c"


def sources(folder, mode):
    # Body-only additions. Verify the actual source anchors, inheriting the previous HTTP checks.
    catalog = "docs/.vitepress/theme/data/catalog.json"
    assert subprocess.check_output(["git", "show", OLD+":"+catalog], cwd=ROOT) == (ROOT/catalog).read_bytes()
    prior = import_module("claude-repairs")
    report = prior.sources(folder, "staged")
    stage.STEM = STEM
    stage.RECEIPT = HERE/(STEM+"-stage.json")
    old = HERE/"claude-repairs-sources.json"
    assert report == read(old)
    result = dict(inherited=digest(old), catalog=digest(ROOT/catalog), models=report["models"],
                  papers=report["papers"], paper_urls=report["paper_urls"], links=report["article_links"])
    path = HERE/(STEM+"-sources.json")
    if mode == "ordinary":
        write(path, result)
    else:
        assert read(path) == result
    return result


def command(cwd, args, *, standard=False, network=False, fail=None):
    cmd = [sys.executable, "-I", "-B", "-X", "utf8"]
    if standard:
        cmd.append("-S")
    if not network:
        cmd += ["-c", """import runpy, sys, urllib.request, socket
def guard(*args, **kwargs):
    raise RuntimeError("network access during offline check")
urllib.request.urlopen = guard
socket.socket.connect = guard
sys.argv.pop(0)
runpy.run_path(sys.argv[0], run_name="__main__")"""]
    p = subprocess.run(cmd+args, cwd=cwd, capture_output=True, timeout=360)
    if fail:
        assert p.returncode and fail in p.stderr.decode(), p.stderr[-700:]
        return
    assert p.returncode == 0, p.stderr[-900:]
    return p.stdout.decode()


def archive(work, temp, name):
    cwd, meta = unpack(work, temp, name, name)
    for key, h in read(HERE/(name+"-bundle.json"))["members"].items():
        if key != "START.txt":
            assert digest(ROOT/key) == h
    return cwd, meta


def grade(work, temp, cases):
    cwd, meta = archive(work, temp, STEM)
    lab = "labs/165-repair-submissions/score_logs.py"
    view = json.loads(command(cwd, [lab], standard=True))
    assert view == read(ROOT/"labs/165-repair-submissions/score-view.json")
    if cases is not None:
        assert cases == view["cases"]
    counts = view["eleven_by_four"]
    assert counts["resolved"] == 19 and sum(counts.values()) == 44
    assert len(view["cases"]) == 8 and len(view["line_numbers"]) == 4
    for row in view["cases"]:
        assert json.loads(command(cwd, [lab,"--case",row["state"]],standard=True)) == row
    command(cwd,[lab, "--replay"],fail="FileNotFoundError")
    online = command(cwd,[lab, "--fetch"],network=True).splitlines()
    offline = command(cwd,[lab, "--replay"]).splitlines()
    assert online[0] == offline[0] and online[0].startswith("Verified 79 fixed files.")
    assert offline[1] == "Matched 14 constructed cases, 8 report/output pairs and 44 issue/submission combinations."
    assert json.loads("\n".join(online[1:])) == json.loads("\n".join(offline[2:])) == view
    paths = sorted(f for f in (cwd/".references").rglob("*") if f.is_file())
    lengths = sum(f.stat().st_size for f in paths)
    assert len(paths) == 79 and lengths == 3159476
    for key in ("grading.py","test_output.txt","verified-test.parquet"):
        f = next(f for f in paths if f.name == key)
        original = f.read_bytes()
        f.write_bytes(b"damaged")
        command(cwd,[lab, "--replay"],fail="ValueError" if key.endswith("parquet") else "AssertionError")
        assert f.read_bytes() == b"damaged"
        f.write_bytes(original)
    return dict(archive=meta, inputs=len(paths), bytes=lengths, offline=offline[:2],
                rejected=["missing cache", "grading.py", "test_output.txt", "verified-test.parquet"],
                lines=view["line_numbers"], excluded=counts)


def shift(work, temp):
    cwd, meta = archive(work, temp, "shift-reload")
    lab = "labs/53-low-rank-adaptation/verify_boundaries.py"
    cases = []
    for width, scale in product(range(1, 6), range(3)):
        r = json.loads(command(cwd, [lab,"--width",str(width),"--scale",str(scale)], standard=True))
        a = r["adapter"]
        expected = [[1,3],[2,4]][:max(width-2,0)]
        assert r["sequence"]["scored"] == expected and r["sequence"]["after"] == len(expected)
        assert r["no_prompt"]["after"] == 0 and r["with_prompt"]["scored"] == [[0,3]]
        assert a["separate"] == a["restored"] == 8-2*scale and a["duplicated"] == 8-4*scale
        cases.append([width,scale,len(expected),a["restored"],a["duplicated"]])
    fixture = json.loads(command(cwd, [lab,"--labs"]))["fixtures"]
    assert fixture["duplicate_refused"] and fixture["lab53_max_abs"] == [0.,0.]
    assert fixture["targets"] == {"single":52,"double":113} and fixture["double_by_turn"] == [57,56]
    assert [len(v) for v in fixture["train"].values()] == [12,12]
    assert fixture["train"]["single"] == read(ROOT/"research/reading/algo-sft-20261211.json")["alignment"]["single_turn_train"]
    data = read(cwd/"labs/54-small-sft/data/dialogues.json")["examples"]
    for i, n in [(0,4),(1,13)]:
        assert sum(len(m["content"])+1 for m in data[i]["messages"] if m["role"]=="assistant") == n
    return dict(archive=meta, cases=cases, fixtures=fixture)


def downloads(work, cases=None):
    with TemporaryDirectory() as folder:
        tmp = Path(folder).resolve()
        return dict(logs=grade(work, tmp, cases), shift=shift(work, tmp))


def browser(cli, port, mode):
    work = ROOT / "tmp" / (STEM + "-" + mode + "-reader")
    work.mkdir(exist_ok=True)
    template = HERE / (STEM + ".js")
    script = work / "run.js"
    settings=dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/",work=work.as_posix())
    script.write_text(template.read_text("utf8").replace("__CONFIG__", json.dumps(settings)), "utf8")
    ui = import_module("kimi-sparse").exercise(cli, script)
    assert len(ui["routes"]) == 6 and [l["width"] for l in ui["layouts"]] == [320,390,1280]
    ui.update(downloads=downloads(work,ui["cases"]), script=digest(template),
              screenshots={str(w):digest(work/f"ledger-{w}.png") for w in (320,390,1280)})
    if mode=="staged":
        ordinary=read(HERE/(STEM+"-ordinary-browser.json"))
        for key in ("routes","cases","downloads","script"):
            assert ui[key] == ordinary[key]
    write(HERE/(STEM+"-"+mode+"-browser.json"),ui)
    print(mode,len(ui["cases"]),[(l["width"],l["after"]-l["before"]) for l in ui["layouts"]],flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    action=sys.argv[1]
    if action=="bind":
        base.bind(STEM, STEM)
    elif action=="stage":
        assert stage.STEM == STEM and stage.RECEIPT == HERE/(STEM+"-stage.json")
        stage.build()
    elif action=="sources":
        print(sources(Path(sys.argv[2]),sys.argv[3]))
    elif action=="browser":
        browser(sys.argv[2],int(sys.argv[3]),sys.argv[4])
    elif action=="replay":
        with TemporaryDirectory() as d:
            from shutil import copyfile
            for key in (STEM, "shift-reload"):
                filename=key+".zip"
                copyfile(ROOT/"docs/public/labs"/key/filename,Path(d)/filename)
            result=downloads(Path(d))
            print(result["logs"]["inputs"],len(result["shift"]["cases"]),result["shift"]["fixtures"]["targets"])
    else:
        raise ValueError(action)
