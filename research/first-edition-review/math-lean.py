"""Compare on-disk page modules and actual formula DOM for direct and client navigation."""
from hashlib import sha256
import json
from pathlib import Path
import re
import secrets
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

DIST=ROOT/"docs/.vitepress/dist"
JS=Path(__file__).with_suffix(".js")
URL="http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/"


def modules():
    root=DIST/"assets"
    def summary(paths):
        rows=[]
        for path in paths:
            raw=path.read_bytes()
            rows.append((path.name,len(raw),raw.count(b'katex-mathml'),sha256(raw).hexdigest()))
        return dict(count=len(rows),bytes=sum(r[1] for r in rows),markers=sum(r[2] for r in rows),
                    over500k=sum(r[1]>500000 for r in rows),largest=sorted(rows,key=lambda r:-r[1])[:5],
                    sha256=sha256(json.dumps(sorted(rows)).encode()).hexdigest())
    lean=list(root.glob("*.md.*.lean.js"))
    full=[p.with_name(p.name.replace(".lean.js",".js")) for p in lean]
    assert len(lean)>=509 and all(p.is_file() for p in full)
    return dict(lean=summary(lean),full=summary(full),
                index=summary((root/"chunks").glob("@localSearchIndexroot.*.js")))


def browser(cli,phase,width,theme):
    work=ROOT/".references/math-lean"/phase/str(width)
    work.mkdir(parents=True,exist_ok=True)
    cfg=dict(url=URL,width=width,theme=theme)
    flow=work/"check.js"
    flow.write_bytes(JS.read_text("utf8").replace("__CONFIG__",json.dumps(cfg)).encode())
    cmd=["node",cli,"-s=math-"+secrets.token_hex(4)]
    try:
        subprocess.run(cmd+["open","about:blank"],capture_output=True,check=True,timeout=90)
        result=subprocess.run(cmd+["--raw","run-code","--filename",str(flow)],capture_output=True,timeout=240)
        (work/"check.log").write_bytes(result.stdout+result.stderr)
        if result.returncode or not result.stdout.lstrip().startswith(b"{"):
            raise RuntimeError((result.stdout+result.stderr).decode("utf8","replace")[:1400])
        data=json.loads(result.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert not data["errors"] and len(data["checks"])==6,data["errors"][:3]
    for c in data["checks"]:
        for r in c["resources"]:
            assert (DIST/"assets"/r["file"]).stat().st_size==r["decoded"]
    print(width,[(c["name"],c["first"],c["count"]) for c in data["checks"]],flush=True)
    return data


if __name__=="__main__":
    assert __debug__
    cli,phase=sys.argv[1:]
    assert phase in ("before","after")
    build=read(HERE/(("field-evidence" if phase=="before" else "math-lean")+"-build.json"))
    stats=modules()
    assert build["exit"]==0
    print(stats["lean"]["count"],stats["lean"]["bytes"],flush=True)
    runs=[browser(cli,phase,*info) for info in [(320,"dark"),(1280,"light")]]
    write(HERE/("math-lean-"+phase+".json"),dict(commit=build["commit"],modules=stats,runs=runs,
        script=digest(JS),driver=digest(Path(__file__)),scope="两次本地浏览器会话。逐式比对同页 HTML 与当前 DOM。脚本测量只含相应页面模块，不是首屏总流量或耗时。"))
