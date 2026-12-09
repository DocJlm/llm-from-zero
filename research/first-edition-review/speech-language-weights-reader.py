"""Test live navigation, every weighting and the three checked display states."""
import json
from pathlib import Path
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

WORK=ROOT/".references/speech-language-weights-20261209"
OUT=ROOT/"output/playwright/speech-language-weights"
URL="http://127.0.0.1:4267/llm-from-zero/zh-cn"
SCRIPT=Path(__file__).with_suffix(".js")


def browser(width,theme):
    work=WORK/str(width)
    work.mkdir(exist_ok=True,parents=True)
    settings=dict(root=URL,width=width,theme=theme,out=OUT.as_posix())
    script=work/"flow.js"
    script.write_text(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(settings)),"utf8")
    cmd=["node",sys.argv[1],"-s=weights-"+str(width)]
    try:
        subprocess.run(cmd+["open",URL+"/"],check=True,capture_output=True,timeout=120)
        (work/"start.txt").write_bytes(subprocess.check_output(cmd+["--raw","snapshot"],timeout=60))
        r=subprocess.run(cmd+["--raw","run-code","--filename",str(script)],capture_output=True,timeout=240)
        (work/"browser.log").write_bytes(r.stdout+b"\n"+r.stderr)
        if r.returncode or not r.stdout.strip().startswith(b"{"):
            raise RuntimeError((r.stdout+r.stderr).decode("utf8","replace")[:1100])
        report=json.loads(r.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert not report["errors"],report["errors"]
    assert len(report["views"])==12 and len(report["captures"])==3
    report["captures"]={name:digest(OUT/name) for name in report["captures"]}
    print(width,len(report["views"]),flush=True)
    return report


if __name__=="__main__":
    assert __debug__
    OUT.mkdir(exist_ok=True,parents=True)
    runs=[browser(w,t) for w,t in [(320,"dark"),(360,"light"),(1280,"light")]]
    write(SCRIPT.with_suffix(".json"),dict(build=read(HERE/"speech-language-weights-build.json")["commit"],runs=runs))
