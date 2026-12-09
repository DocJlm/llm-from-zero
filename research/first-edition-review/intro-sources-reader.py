"""Run the browser check with the Playwright CLI entrypoint as the only argument."""
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read, write

SHOTS = ROOT / "output/playwright/intro-sources"
TEMP = ROOT / ".references/intro-sources-20261209"
NAME = "first-four-labs.zip"
ZIP = Path("labs/first-four-labs") / NAME
PROGRAM = "labs/01-one-parameter/train.py"
ROOT_URL = "http://127.0.0.1:4267/llm-from-zero/zh-cn"
JS = Path(__file__).with_suffix(".js")


def inspect_zip(file):
    public = ROOT / "docs/public" / ZIP
    dist = ROOT / "docs/.vitepress/dist" / ZIP
    assert digest(file) == digest(public) == digest(dist)
    with ZipFile(file) as z:
        assert z.testzip() is None
        member = "first-four-labs/" + PROGRAM
        assert z.namelist().count(member) == 1
        source = z.read(member)
        assert source == (ROOT / PROGRAM).read_bytes()
    return source


def number(x):
    return str(int(x)) if x == int(x) else str(float(x))


def replay(file):
    source = inspect_zip(file)
    expected = [[] for _ in range(5)]
    with TemporaryDirectory(dir=TEMP) as tmp:
        path = Path(tmp) / PROGRAM
        path.parent.mkdir(parents=True)
        path.write_bytes(source)
        for rate in ["0.1", "0.2", "0.5", "0.4"]:
            cmd = ["python", PROGRAM, "--steps", "4", "--rate", rate, "--input", "3"]
            result = json.loads(subprocess.check_output(cmd + ["--json"], cwd=tmp))
            assert len(result["history"]) == 5
            for n, state in enumerate(result["history"]):
                error = -2 * (1 - 5*Fraction(rate))**n
                w = error + 2
                loss = Fraction(5, 2) * error**2
                assert state == dict(step=n, weight=w, loss=loss, gradient=5*error)
                if rate != "0.4":
                    expected[n].extend([rate, number(w), number(loss), number(3*w)])
            assert result["inference"] == dict(input=3, weight=w, prediction=3*w)
            if rate == "0.1":
                table = subprocess.check_output(cmd, cwd=tmp, text=True)
                assert table.splitlines()[-2].split() == ["4", "1.875000", "0.039062", "-0.625000"]
                guide = (ROOT / "docs/zh-cn/labs/one-parameter.md").read_text("utf8").splitlines()
                i = guide.index(" ".join(cmd) + " --json > four-steps.json")
                code = "import json, pathlib; r = json.loads(pathlib.Path('four-steps.json').read_bytes()); print(r['history'][4]['loss'], r['inference']['prediction'])"
                assert guide[i+1] == 'python -c "' + code + '"'
                # Use the exact two verified commands in a new directory, including PS redirection.
                ps = ["pwsh", "-NoProfile", "-NonInteractive", "-Command"]
                output = subprocess.check_output(ps + ["\n".join(guide[i:i+2])], cwd=tmp, text=True)
                assert read(Path(tmp) / "four-steps.json") == result
                assert output.strip() == "0.0390625 5.625"
    return expected, dict(archive=digest(file), program=digest(ROOT / PROGRAM),
                          table=table.splitlines(), powershell=output.strip(), checked_states=20)


def browser(cli, width, theme, expected):
    work = TEMP / str(width)
    work.mkdir(exist_ok=True, parents=True)
    conf = dict(width=width, theme=theme, shots=SHOTS.as_posix(), work=work.as_posix(),
                root=ROOT_URL, expected=expected, archive=NAME)
    path = work / "run.js"
    path.write_text(JS.read_text("utf8").replace("__CONFIG__",json.dumps(conf)), "utf8")
    cmd = ["node", cli, "-s=intro-"+str(width)]
    try:
        subprocess.run(cmd+["open",ROOT_URL+"/"], check=True, capture_output=True, timeout=120)
        text = subprocess.check_output(cmd+["--raw","snapshot"], timeout=60)
        (work / "initial.txt").write_bytes(text)
        result = subprocess.run(cmd+["--raw","run-code","--filename",str(path)],capture_output=True,timeout=240)
        (work / "result.log").write_bytes(result.stdout+b"\n"+result.stderr)
        if result.returncode or not result.stdout.strip().startswith(b"{"):
            raise RuntimeError((result.stdout+result.stderr).decode("utf8","replace")[:1400])
        d = json.loads(result.stdout)
    finally:
        subprocess.run(cmd+["close"], capture_output=True, timeout=60)
    assert not d["errors"], d["errors"]
    assert d["checkedStates"] == 15 and len(d["captures"]) == 3
    d["captures"] = {name:digest(SHOTS / name) for name in d["captures"]}
    calculated, d["download"] = replay(work / NAME)
    assert calculated == expected
    print(width,theme,"OK",flush=True)
    return d


if __name__ == "__main__":
    assert not sys.flags.optimize
    SHOTS.mkdir(exist_ok=True, parents=True)
    TEMP.mkdir(exist_ok=True, parents=True)
    expected, _ = replay(ROOT / "docs/public" / ZIP)
    runs = [browser(sys.argv[1],w,t,expected) for w,t in [(320,"dark"),(360,"light"),(1280,"light")]]
    write(JS.with_suffix(".json"), dict(build=read(HERE/"intro-sources-build.json")["commit"],
          viewport_height=900, capture_height=2000, expected=expected, runs=runs))
