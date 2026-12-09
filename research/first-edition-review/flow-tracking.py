"""Exercise the local Lab111 preview. Fault injections change responses only in isolated browser contexts."""
from importlib import import_module
import json
from pathlib import Path
import secrets
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

STEM="flow-tracking"
WORK=ROOT/".references"/STEM
SHOTS=ROOT/"output/playwright"/STEM
ENTRY="http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/flow-matching#flow-point-errors"


def run(cli,kind,width=360):
    script=HERE/(STEM+"-"+kind+".js")
    folder=WORK/(kind+"-"+str(width))
    folder.mkdir(parents=True,exist_ok=True)
    SHOTS.mkdir(parents=True,exist_ok=True)
    cfg=dict(entry=ENTRY,width=width,work=folder.as_posix(),shots=SHOTS.as_posix())
    if kind=="after":
        cfg["routes"]=import_module("part16-lab111-points-reader").ROUTES
    flow=folder/"run.js"
    flow.write_bytes(script.read_text("utf8").replace("__CFG__",json.dumps(cfg)).encode())
    cmd=["node",cli,"-s=flow-"+secrets.token_hex(4)]
    try:
        subprocess.run([*cmd,"open","about:blank"],capture_output=True,check=True,timeout=120)
        proc=subprocess.run([*cmd,"--raw","run-code","--filename",str(flow)],capture_output=True,timeout=390)
        (folder/"run.log").write_bytes(proc.stdout+proc.stderr)
        if proc.returncode or not proc.stdout.lstrip().startswith(b"{"):
            raise RuntimeError((proc.stdout+proc.stderr).decode("utf8","replace")[:1750])
        row=json.loads(proc.stdout)
    finally:
        subprocess.run([*cmd,"close"],capture_output=True,timeout=60)
    assert not row["errors"],row["errors"][:3]
    return row


def fmt(value):
    if 0 < value < 1e-6:
        return f"{value:.3e}".replace("e-0","e-")
    return f"{value:.6f}"


def validate(row,measure,source,width):
    import math
    from hashlib import sha256
    files={}
    expected={}
    for name,h in source["public"].items():
        path=measure.PUBLIC/name
        assert digest(path)==h
        doc=read(path)
        for r in doc["rows"]:
            key=f'{doc["route"]}|{doc["split"]}|{r["nfe"]}|{r["method"]}'
            expected[key]=(doc,r)
    assert len(row["states"])==120 and len(row["audit"])==7
    assert {s["high"]["id"] for s in row["states"]}==expected.keys()
    def check(s,pin):
        doc,r=expected[s["id"]]
        name=measure.reader.NAMES[r["method"]]
        assert s["selected"]==["最大偏差" if pin is None else "固定编号"]
        assert s["slot"]==(None if pin is None else str(pin))
        i=r["worst"] if pin is None else pin
        p,q=(r["actual"],r["fine"]) if pin is None else (r["dots"][i],doc["baseline"][i])
        dist=r["maximum"] if pin is None else math.dist(p,q)
        assert s["point"]==f"橙圈标出 {i} 号点，距离 {fmt(dist)}",(s["id"],s["point"],dist)
        assert s["scores"]==[fmt(r[k]) for k in ("mean","maximum","sliced")],(s["id"],s["scores"])
        assert s["worst"]==str(r["worst"]) and s["pressed"]==[str(r["nfe"]),name]
        assert s["titles"]==[f'{name} · {r["steps"]} 步',"RK4 · 256 步参照"]
        def xy(a):
            return [100+a[0]*87/doc["extent"],100-a[1]*87/doc["extent"]]
        def fingerprint(cloud):
            path="".join("M%.3f %.3fh0.01"%tuple(xy(t)) for t in cloud)
            h=2166136261
            for c in path.encode():
                h=((h^c)*16777619)&0xffffffff
            return [h,len(cloud)]
        assert s["fp"]==[fingerprint(r["dots"]),fingerprint(doc["baseline"])],s["id"]
        for j,t in enumerate([p,q]):
            assert all(abs(v-e)<1e-9 for v,e in zip(s["centers"][j],xy(t),strict=True))
            assert s["coords"][j]=="(%.3f, %.3f)"%tuple(t),(s["coords"][j],t)
            assert s["aria"][j]==s["titles"][j]+f'，{i} 号点坐标 '+s["coords"][j]
        assert s["targets"] and not s["overflow"]
    for sample in row["states"]:
        assert sample["pick"]["id"]==sample["high"]["id"]
        check(sample["high"],None)
        check(sample["pick"],63)
    for action,pin in zip(row["audit"],(63,63,63,0,255,None,63),strict=True):
        check(action,pin)
    assert row["examples"]==[[label,fmt(r["distance"]),fmt(r["max_distance"]),str(r["worst_slot"])]
                             for label,r in zip(["中点法","RK4"],source["examples"][2:4],strict=True)]
    for file in row["screens"]:
        files[file]=digest(SHOTS/file)
    assert len(files)==2
    archive=WORK/("after-"+str(width))/"flow-points.zip"
    assert measure.exercises(archive)==source["examples"]
    return dict(width=width,browser=row["browser"],groups=len(row["states"]),modes=2,
                checks=len(row["states"])*2+len(row["audit"]),audit=row["audit"],examples=row["examples"],
                cases_sha256=sha256(json.dumps(row["states"],sort_keys=True).encode()).hexdigest(),
                download_sha256=digest(archive),screens=files,errors=row["errors"])


if __name__=="__main__":
    assert __debug__
    kind=sys.argv[2]
    if kind in ("old-widths","new-widths"):
        sample=run(sys.argv[1],"widths")
        revision=read(HERE/(STEM+"-build.json"))["commit"]
        sample.update(commit=revision,script=digest(HERE/(STEM+"-widths.js")))
        cases=sample["cases"]
        assert len(cases)==21 and not sample["errors"]
        failed=[r for r in cases if r["doc"]>r["viewport"] or r["off"] or r["labelLines"]!=1]
        assert bool(failed)==(kind=="old-widths"),failed[:2]
        write(HERE/(STEM+"-"+kind+".json"),sample)
        print(len(failed),cases[0],cases[6])
        sys.exit(0)
    assert kind in ("before","after","faults")
    if kind=="before":
        row=run(sys.argv[1],kind)
        assert row["worst"]==["63","2427"] and row["injected"]==1 and row["retry"]==0
        assert "正在读取坐标" in row["message"]
        key=read(HERE/"part12-recompute-build.json")["commit"]
        result=dict(commit=key,script=digest(HERE/(STEM+"-before.js")),observed=row,
                    scope="一次原始切换。随后浏览器把测试集的中点法 16 次替换为重复 Euler 行，响应结束后切到有效组合再切回，仍显示读取中且无重试按钮。未改动静态数据。")
        write(HERE/(STEM+"-before.json"),result)
        print(row)
    else:
        measure=import_module("flow-tracking-data")
        source=read(HERE/(STEM+"-data.json"))
        assert digest(Path(measure.__file__))==source["runner"]
        build=read(HERE/(STEM+"-build.json"))
        assert not build["exit"]
        result=dict(commit=build["commit"],driver=digest(Path(__file__)),
                    script=digest(HERE/(STEM+"-"+kind+".js")))
        if kind=="after":
            result["views"]=[]
            for w in (320,360,1280):
                seen=run(sys.argv[1],kind,w)
                view=validate(seen,measure,source,w)
                result["views"].append(view)
                print(w,view["checks"],view["download_sha256"],flush=True)
            result["scope"]="每视口两种模式各 120 组，另对照键盘切换和边界编号。实际下载并从临时解压目录运行正文五条命令。"
        else:
            row=run(sys.argv[1],kind)
            assert len(row["failures"])==6 and row["reason"] and row["reselected"]
            result["observed"]=row
            print(row)
        write(HERE/(STEM+"-"+kind+".json"),result)
