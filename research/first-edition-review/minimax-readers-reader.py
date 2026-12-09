"""Exercise the two chapter widgets against saved numeric evidence and header sizes."""
from pathlib import Path
import json
import sys
import subprocess
from part17_reader_zip import ROOT,HERE,read,write,digest

WORK=ROOT/".references/minimax-readers-20261209"
OUT=ROOT/"output/playwright/minimax-readers"
URL="http://127.0.0.1:4267/llm-from-zero/zh-cn"
SCRIPT=Path(__file__).with_suffix(".js")


def expected_request():
    clips=read(HERE/"h3-duration-grid-chunks.json")["cases"]
    data={v["frames"]:v for v in clips}
    result=[]
    for r in range(1,401):
        f=r
        while f%17!=5:
            f+=1
        calc=None
        if f in data:
            a=data[f]
            calc=[f'{f} + {a["pad"]} = {f+a["pad"]} 帧',
                  f'{a["encode_clips"]} × 5 − 3 = {a["positions"]} 个位置',
                  f'{a["decode_clips"]} × 17 + 5 = {a["restored"]} 帧']
        result.append(dict(f=f,calc=calc,flipped=((120<=r<=360)!=(f in data)),
                           status="不足 5 秒" if f<120 else "超过 15 秒" if f>360 else "通过时长检查"))
    return result


def expected_groups():
    docs=read(HERE/"music3-model-inventory.json")
    heads=read(ROOT/"research/manifests/music3-model-headers-20261209.json")
    sizes={r["name"]:(r["file_bytes"],r["header_bytes"]) for r in heads["files"]}
    groups=[]
    for mask in range(32):
        parts=[p for i,p in enumerate(docs["components"]) if mask>>i&1]
        elements=sum(p["elements"] for p in parts)
        names={p["key"] for p in parts}
        files=[p for p in docs["files"] if p["file"].split("/")[0] in names]
        tensors=sum(r["tensors"] for r in files)
        total=sum(sizes[r["file"]][0] for r in files)
        head=sum(sizes[r["file"]][1] for r in files)
        groups.append(dict(elements=f"{elements:,}",caption=f"{len(files)} 个文件 · {tensors:,} 个张量",
                      bytes=[f"{total-head:,} 字节",f"+ {head:,} 字节",f"{total:,} 字节",f"{2*elements/2**30:.3f} GiB"]))
    return groups


def browser(width,theme):
    work=WORK/str(width)
    work.mkdir(exist_ok=True,parents=True)
    settings=dict(root=URL,width=width,theme=theme,out=OUT.as_posix(),
                  requests=expected_request(),groups=expected_groups())
    script=work/"flow.js"
    script.write_text(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(settings)),"utf8")
    cmd=["node",sys.argv[1],"-s=minimax-read-"+str(width)]
    try:
        subprocess.run(cmd+["open",URL+"/"],check=True,capture_output=True,timeout=120)
        (work/"start.txt").write_bytes(subprocess.check_output(cmd+["--raw","snapshot"],timeout=60))
        r=subprocess.run(cmd+["--raw","run-code","--filename",str(script)],capture_output=True,timeout=300)
        (work/"browser.log").write_bytes(r.stdout+b"\n"+r.stderr)
        if r.returncode or not r.stdout.strip().startswith(b"{"):
            raise RuntimeError((r.stdout+r.stderr).decode("utf8","replace")[:1300])
        report=json.loads(r.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert not report["errors"],report["errors"]
    assert len(report["shots"])==6 and len(report["hops"])==8
    assert len(report["grid"])==30 and len(report["money"])==37 and set(report["money"])==set(range(32))
    assert set(read(HERE/"h3-duration-grid.json")["outputs"])<={r for r,active in report["grid"] if active}
    report["shots"]={name:digest(OUT/name) for name in report["shots"]}
    print(width,len(report["grid"]),len(report["money"]),flush=True)
    return report


if __name__=="__main__":
    assert __debug__
    OUT.mkdir(exist_ok=True,parents=True)
    runs=[browser(w,t) for w,t in [(320,"dark"),(360,"light"),(1280,"light")]]
    write(SCRIPT.with_suffix(".json"),dict(build=read(HERE/"minimax-readers-build.json")["commit"],runs=runs))
