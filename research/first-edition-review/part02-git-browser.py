"""Exercise lessons 207 and 208 on the local production build. Pass --merge for Lab02."""
from pathlib import Path
import subprocess
import secrets
import sys
import json
from part17_reader_zip import ROOT,HERE,read,write,digest

SCRIPT=Path(__file__).with_suffix(".js")
URL="http://127.0.0.1:4267/llm-from-zero/zh-cn"


def check(width,theme,merge):
    work=ROOT/".references/part03-reader-20261210"/("merge208" if merge else "git208")/str(width)
    work.mkdir(parents=True,exist_ok=True)
    out=ROOT/"output/playwright"/("part02-git-merge" if merge else "part02-git")
    out.mkdir(parents=True,exist_ok=True)
    data=dict(root=URL,width=width,theme=theme,out=out.as_posix(),merge=merge,cases=read(HERE/"part02-git.json")["cases"])
    flow=work/"links.js"
    flow.write_text(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(data)),"utf8")
    cmd=["node",sys.argv[1],"-s=book-"+secrets.token_hex(4)]
    try:
        subprocess.run(cmd+["open",URL+"/"],check=True,capture_output=True,timeout=90)
        r=subprocess.run(cmd+["--raw","run-code","--filename",str(flow)],capture_output=True,timeout=210)
        (work/"run.log").write_bytes(r.stdout+b"\n"+r.stderr)
        if r.returncode or not r.stdout.strip().startswith(b"{"):
            raise RuntimeError((r.stdout+r.stderr).decode("utf8","replace")[:1200])
        result=json.loads(r.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert len(result["hits"])==2 and not result["errors"]
    assert len(result["seen"])==(19 if merge else 17) and set(result["seen"])==set(range(8))
    if merge:
        assert result["sizes"]==[17,22,22,16,17]
        assert all(r["contrast"]>=4.5 for r in result["palette"])
    result["shots"]={s:digest(out/s) for s in result["shots"]}
    print(width,len(result["seen"]),flush=True)
    return result


if __name__=="__main__":
    assert __debug__
    assert sys.argv[2:] in ([],["--merge"])
    merge=sys.argv[2:]==["--merge"]
    stem="part02-git-merge" if merge else "part02-git"
    report=dict(commit=read(HERE/(stem+"-build.json"))["commit"],script=digest(SCRIPT),
                runs=[check(w,t,merge) for w,t in [(320,"dark"),(360,"light"),(1280,"light")]])
    write(HERE/(stem+"-browser.json"),report)
