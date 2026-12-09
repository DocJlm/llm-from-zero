"""Check the four recovery choices and rerun the two listings in each downloaded ZIP."""
from importlib import import_module
import json
from pathlib import Path
import secrets
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

measure = import_module("resume-cursor-data")
URL = "http://127.0.0.1:4267/llm-from-zero/zh-cn"
STEM = "resume-cursor"
WORK = ROOT/".references"/STEM
OUT = ROOT/"output/playwright"/STEM
SCRIPT = Path(__file__).with_suffix(".js")


def browser(cli,width,theme,data):
    work=WORK/str(width)
    work.mkdir(parents=True,exist_ok=True)
    cfg=dict(url=URL+"/course/12-training-systems/training-plan-and-recovery",
             width=width,theme=theme,work=work.as_posix(),out=OUT.as_posix(),
             paths=data["paths"],code=measure.listings())
    flow=work/"resume.js"
    flow.write_bytes(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(cfg)).encode())
    cmd=["node",cli,"-s=cursor-"+secrets.token_hex(4)]
    try:
        subprocess.run(cmd+["open",URL+"/"],check=True,capture_output=True,timeout=120)
        result=subprocess.run(cmd+["--raw","run-code","--filename",str(flow)],capture_output=True,timeout=190)
        (work/"run.log").write_bytes(result.stdout+result.stderr)
        if result.returncode or not result.stdout.lstrip().startswith(b"{"):
            raise RuntimeError((result.stdout+result.stderr).decode("utf8","replace")[:1550])
        run=json.loads(result.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert not run["errors"] and len(run["shots"])==2 and len(run["states"])==6 and len(run["layouts"])==7
    run["shots"]={s:digest(OUT/s) for s in run["shots"]}
    archive=work/"training-systems.zip"
    assert run["download"]==archive.name and digest(archive)==data["archive"]
    assert measure.examples(archive)==data["examples"]
    run["download_sha256"]=digest(archive)
    print(width,theme,len(run["states"]),run["download_sha256"],flush=True)
    return run


if __name__=="__main__":
    assert __debug__
    build=read(HERE/(STEM+"-build.json"))
    data=read(HERE/(STEM+"-data.json"))
    assert build["exit"]==0 and data["runner"]==digest(Path(measure.__file__))
    OUT.mkdir(parents=True,exist_ok=True)
    runs=[browser(sys.argv[1],w,t,data) for w,t in [(320,"dark"),(360,"light"),(1280,"light")]]
    write(SCRIPT.with_suffix(".json"),dict(commit=build["commit"],script=digest(SCRIPT),
          driver=digest(Path(__file__)),runs=runs,
          scope="第 1215 节的两步对照、键盘、展开题、正文代码、七档字号和链接。各视口实际下载后在临时目录运行两份标准库示例。未在浏览器执行 PyTorch 代码。"))
