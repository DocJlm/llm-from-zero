"""Exercise the new Pythia path from a local production preview, then check the actual download."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT, HERE, digest, read, write

INTRO = import_module("intro-sources-reader")
WORK = ROOT / ".references/pythia-steps-20261209"
SHOTS = ROOT / "output/playwright/pythia-steps"
JS = Path(__file__).with_suffix(".js")
ZIP = INTRO.NAME
CHECK = "labs/02-model-budget/"


def browser(cli, width, theme):
    work = WORK / str(width)
    work.mkdir(exist_ok=True, parents=True)
    conf = dict(width=width, theme=theme, shots=SHOTS.as_posix(), work=work.as_posix(),
                root=INTRO.ROOT_URL, archive=ZIP)
    source = work / "check.js"
    source.write_text(JS.read_text("utf8").replace("__CONFIG__",json.dumps(conf)), "utf8")
    cmd = ["node", cli, "-s=steps-"+str(width)]
    try:
        subprocess.run(cmd+["open",INTRO.ROOT_URL+"/"], check=True, capture_output=True, timeout=120)
        (work/"initial.txt").write_bytes(subprocess.check_output(cmd+["--raw","snapshot"], timeout=60))
        result = subprocess.run(cmd+["--raw","run-code","--filename",str(source)],capture_output=True,timeout=180)
        (work / "result.log").write_bytes(result.stdout+b"\n"+result.stderr)
        if result.returncode or not result.stdout.strip().startswith(b"{"):
            raise RuntimeError((result.stdout+result.stderr).decode("utf8","replace")[:1200])
        d = json.loads(result.stdout)
    finally:
        subprocess.run(cmd+["close"], capture_output=True, timeout=60)
    assert not d["errors"], d["errors"]
    assert len(d["captures"]) == 3
    d["captures"] = {name:digest(SHOTS / name) for name in d["captures"]}
    path = work / ZIP
    receipt = read(ROOT/"research/starter-downloads-v1/replay.json")
    assert digest(path)==receipt["sha256"]
    _, d["download"] = INTRO.replay(path)
    with TemporaryDirectory(dir=work) as tmp, ZipFile(path) as z:
        assert z.namelist()==["first-four-labs/"+n for n in receipt["members"]]
        for name in receipt["members"]:
            data = z.read("first-four-labs/"+name)
            assert data==(ROOT/name).read_bytes()
            if name.startswith(CHECK):
                (Path(tmp)/Path(name).name).write_bytes(data)
        py = [sys.executable,"-B","-X","utf8"]
        table = subprocess.check_output(py+["storage.py"],cwd=tmp,text=True).splitlines()
        assert table[1].split()==["a39f36b1","95592502","6","166019180","10672","166029852"]
        assert table[2].split()==["de3e4e2d","70426624","0","281706496","8680","281715176"]
        tested = subprocess.run(py+["test_count_model.py"],cwd=tmp,capture_output=True,check=True)
        assert b"Ran 5 tests" in tested.stderr
        d.update(files=len(receipt["members"]), storage=table, parameter_tests=5)
    print(width,theme,"OK",flush=True)
    return d


if __name__ == "__main__":
    assert not sys.flags.optimize
    SHOTS.mkdir(exist_ok=True, parents=True)
    INTRO.TEMP = WORK
    runs = [browser(sys.argv[1],w,t) for w,t in [(320,"dark"),(360,"light"),(1280,"light")]]
    write(JS.with_suffix(".json"), dict(build=read(HERE/"pythia-steps-build.json")["commit"],
          viewport_height=900, capture_height=1400, runs=runs))
