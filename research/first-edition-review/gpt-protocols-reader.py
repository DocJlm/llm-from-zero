"""Verify navigation, the reader choices and both copies of the linked download."""
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

bundle = import_module("gpt-protocols-bundle")
WORK = ROOT/".references/gpt-protocols-20261209"
SHOTS = ROOT/"output/playwright/gpt-protocols"
ROOT_URL = "http://127.0.0.1:4267/llm-from-zero/zh-cn"
SCRIPT = Path(__file__).with_suffix(".js")


def browser(cli,width,theme):
    work = WORK/str(width)
    work.mkdir(exist_ok=True,parents=True)
    conf = dict(root=ROOT_URL,width=width,theme=theme,work=work.as_posix(),shots=SHOTS.as_posix(),
                questions=read(ROOT/"docs/.vitepress/theme/data/mod7-test.json")["questions"])
    source=work/"check.js"
    source.write_text(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(conf)),"utf8")
    cmd=["node",cli,"-s=gpt-"+str(width)]
    try:
        subprocess.run(cmd+["open",ROOT_URL+"/"],check=True,capture_output=True,timeout=120)
        (work/"initial.txt").write_bytes(subprocess.check_output(cmd+["--raw","snapshot"],timeout=60))
        p=subprocess.run(cmd+["--raw","run-code","--filename",str(source)],capture_output=True,timeout=240)
        (work/"browser.log").write_bytes(p.stdout+b"\n"+p.stderr)
        if p.returncode or not p.stdout.strip().startswith(b"{"):
            raise RuntimeError((p.stdout+p.stderr).decode("utf8","replace")[:1200])
        report=json.loads(p.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert not report["errors"],report["errors"]
    assert report["files"]==["early.zip","oss.zip"]
    assert len(report["views"])==(49 if width==1280 else 11)
    assert len(report["captures"])==3
    assert digest(work/"early.zip")==digest(work/"oss.zip")==digest(bundle.DEST)
    report["results"]=bundle.replay(work/"early.zip")
    report["captures"]={name:digest(SHOTS/name) for name in report["captures"]}
    print(width,theme,len(report["views"]),flush=True)
    return report


if __name__=="__main__":
    assert __debug__
    SHOTS.mkdir(exist_ok=True,parents=True)
    runs=[browser(sys.argv[1],w,t) for w,t in [(320,"dark"),(360,"light"),(1280,"light")]]
    write(SCRIPT.with_suffix(".json"),dict(build=read(HERE/"gpt-protocols-build.json")["commit"],
          viewport_height=900,capture_height=1750,runs=runs))
