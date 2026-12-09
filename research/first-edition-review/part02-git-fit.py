"""Compare the same reading preferences in the normal and staged local production sites."""
from pathlib import Path
import json
import secrets
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

SCRIPT=Path(__file__).with_suffix(".js")


def browser(theme,old):
    name="part02-git-fit"+("-before" if old else "")
    work=ROOT/".references/part03-reader-20261210"/name/theme
    work.mkdir(exist_ok=True,parents=True)
    out=ROOT/"output/playwright"/name
    out.mkdir(exist_ok=True,parents=True)
    url=f"http://127.0.0.1:{4267 if old else 4268}/llm-from-zero/zh-cn/course/02-computer-python/git-and-reading-projects"
    config=dict(theme=theme,old=old,out=out.as_posix(),url=url)
    flow=work/"check.js"
    flow.write_text(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(config)),"utf8")
    cmd=["node",sys.argv[1],"-s=fit-"+secrets.token_hex(4)]
    try:
        subprocess.run(cmd+["open",url],check=True,capture_output=True,timeout=90)
        r=subprocess.run(cmd+["--raw","run-code","--filename",str(flow)],capture_output=True,timeout=180)
        (work/"run.log").write_bytes(r.stdout+b"\n"+r.stderr)
        if r.returncode or not r.stdout.strip().startswith(b"{"):
            raise RuntimeError((r.stdout+r.stderr).decode("utf8","replace")[:1000])
        result=json.loads(r.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=45)
    assert not result["errors"] and len(result["runs"])==112
    result["shots"]={n:digest(out/n) for n in result["shots"]}
    result["failed"]=[r for r in result["runs"] if not r["ok"]]
    assert bool(result["failed"])==old
    print(theme,len(result["runs"]),len(result["failed"]),flush=True)
    return result


if __name__=="__main__":
    if not __debug__ or sys.argv[2:] not in (["--before"],["--after"]):
        raise RuntimeError("supply Playwright CLI file followed by --before or --after")
    old=sys.argv[2]=="--before"
    build=read(HERE/("part02-git-merge-build.json" if old else "part02-git-fit-build.json"))
    assert build["exit"]==0
    report=dict(commit=build["commit"],script=digest(SCRIPT),before=old,
                runs=[browser(theme,old) for theme in ("dark","light")])
    write(HERE/("part02-git-fit-before.json" if old else "part02-git-fit-after.json"),report)
