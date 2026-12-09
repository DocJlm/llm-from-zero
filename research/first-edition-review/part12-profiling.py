"""Exercise both recorded workloads, including all displayed samples, from the regular preview."""
from importlib import import_module
import json
from pathlib import Path
import re
import secrets
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

measure = import_module("part12-profiling-data")
URL = "http://127.0.0.1:4267/llm-from-zero/zh-cn"
STEM = "part12-profiling"
WORK = ROOT/".references"/STEM
OUT = ROOT/"output/playwright"/STEM
SCRIPT = Path(__file__).with_suffix(".js")


def browser(cli,width,theme,data):
    work=WORK/str(width)
    work.mkdir(parents=True,exist_ok=True)
    listing=re.findall(r"^~~~python\n(.*?)^~~~",measure.DOC.read_text("utf8"),re.S|re.M)[2]
    cfg=dict(root=URL,width=width,theme=theme,work=work.as_posix(),out=OUT.as_posix(),
             sessions=data["sessions"],listing=listing,prior=measure.COMMIT)
    flow=work/"chart.js"
    flow.write_bytes(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(cfg)).encode())
    cmd=["node",cli,"-s=rates-"+secrets.token_hex(4)]
    try:
        subprocess.run(cmd+["open",URL+"/"],check=True,capture_output=True,timeout=120)
        result=subprocess.run(cmd+["--raw","run-code","--filename",str(flow)],capture_output=True,timeout=190)
        (work/"run.log").write_bytes(result.stdout+result.stderr)
        if result.returncode or not result.stdout.lstrip().startswith(b"{"):
            raise RuntimeError((result.stdout+result.stderr).decode("utf8","replace")[:1550])
        run=json.loads(result.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert not run["errors"] and len(run["shots"])==3 and len(run["states"])==17
    run["shots"]={s:digest(OUT/s) for s in run["shots"]}
    archive=work/"training-systems.zip"
    assert run["download"]==archive.name and digest(archive)==data["archive"]
    assert measure.run_examples(archive,measure.DOC.read_text("utf8"))==data["examples"]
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
          scope="从 1215 进入 1204，核切换和按键、七档字号下的样本与条长、代码、来源地址与下载，随后回到 1215。下载 ZIP 复跑两段标准库代码。模拟视口，未访问外部来源或运行训练。"))
