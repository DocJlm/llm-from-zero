"""Compare the integer sums with a bitwise oracle and replay Lab77 from each download."""
from importlib import import_module
import json
from pathlib import Path
import secrets
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

measure = import_module("integer-accumulator-data")
URL = "http://127.0.0.1:4267/llm-from-zero/zh-cn"
STEM = "integer-accumulator"
WORK = ROOT/".references"/STEM
OUT = ROOT/"output/playwright"/STEM
SCRIPT = Path(__file__).with_suffix(".js")


def browser(cli,width,theme,data):
    work=WORK/str(width)
    work.mkdir(parents=True,exist_ok=True)
    cfg=dict(url=URL+"/course/13-inference-deployment/affine-quantization",
             width=width,theme=theme,work=work.as_posix(),out=OUT.as_posix(),
             rows=data["paths"],pairs=measure.PAIRS,code=measure.listing())
    flow=work/"accum.js"
    flow.write_bytes(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(cfg)).encode())
    cmd=["node",cli,"-s=accum-"+secrets.token_hex(4)]
    try:
        subprocess.run(cmd+["open",URL+"/"],check=True,capture_output=True,timeout=120)
        result=subprocess.run(cmd+["--raw","run-code","--filename",str(flow)],capture_output=True,timeout=190)
        (work/"run.log").write_bytes(result.stdout+result.stderr)
        if result.returncode or not result.stdout.lstrip().startswith(b"{"):
            raise RuntimeError((result.stdout+result.stderr).decode("utf8","replace")[:1550])
        run=json.loads(result.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert not run["errors"] and len(run["shots"])==2 and len(run["states"])==24 and len(run["layouts"])==7
    run["shots"]={s:digest(OUT/s) for s in run["shots"]}
    archive=work/"inference-experiments.zip"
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
          scope="第 1306 节。比对每步的精确值、回绕与饱和，测试三种输入、四档位宽、正序和倒序、七档字号、键盘和锚点。每个视口下载后复算固定包与正文代码。"))
