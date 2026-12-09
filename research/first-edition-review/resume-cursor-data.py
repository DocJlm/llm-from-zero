"""Derive the scalar update by exact loss differences. Verify the archived records independently."""
from fractions import Fraction
from hashlib import sha256
from math import isfinite
from pathlib import Path
import json
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT,HERE,digest,read,write

PACK=read(HERE/"part12-bundle.json")
DOC=ROOT/"docs/zh-cn/course/12-training-systems/training-plan-and-recovery.md"
LABELS=["完整","清空动量","跳过一批","两处都改"]
CMD=[sys.executable,"-B","-S","-X","utf8"]


def reference():
    rows=[]
    for k,label in enumerate(LABELS):
        seq=[0,4,6] if k>=2 else [0,2,4]
        weight=history=Fraction(0)
        updates=[]
        for step,i in enumerate(seq,1):
            if step==2 and k%2:history=Fraction(0)
            pair=[2,6,1,3,3,5,-1,1][i:i+2]
            def loss(w):
                return sum((w-y)**2 for y in pair)/4
            # Exact centered difference for a quadratic, with a total interval of one.
            g=loss(weight+Fraction(1,2))-loss(weight-Fraction(1,2))
            history=history/2+g
            weight=weight-history/2
            numbers=(Fraction(sum(pair),2),g,history,weight)
            assert all(x.denominator==1 for x in numbers)
            updates.append(dict(step=step,ids=[i,i+1],cursor=i+2,mean=int(numbers[0]),gradient=int(g),
                                momentum=int(history),weight=int(weight)))
        first,second,third=updates
        assert (first["weight"],first["momentum"],first["cursor"])==(2,-4,2)
        line=f'| {label} | {seq[1]}、{seq[1]+1} | {second["weight"]} | {third["weight"]} |'
        assert line in DOC.read_text("utf8")
        rows.append(dict(label=label,clear=bool(k%2),skip=k>=2,updates=updates))
    assert [r["updates"][2]["weight"] for r in rows]==[4,3,3,2]
    return rows


def format_update(r):
    return f'{r["step"]} {tuple(r["ids"])} {r["gradient"]:.1f} {r["momentum"]:.1f} {r["weight"]:.1f}'


def listings():
    snippets=re.findall(r"^```python\n(.*?)^```",DOC.read_text("utf8"),re.M|re.S)
    assert len(snippets)==3 and snippets[1].startswith("import torch.distributed")
    return {"resume_pair.py":snippets[0],"read_boundary.py":snippets[2]}


def archives(folder):
    base=folder/"labs/72-data-parallel-training/results"
    outputs=[]
    runs={}
    for name,success in [("reference-v1",False),("reference-linux-v1",True)]:
        p=base/name
        root=read(p/"run.json")
        assert root["status"]==("complete" if success else "failed")
        outputs.append(name+" "+root["status"])
        runs[name]={}
        for role in ("reference","rank-0","rank-1"):
            log=read(p/(role+"-progress.json"))
            counts={k:v["completed"] for k,v in log["actual"].items()}
            expected=success or role=="reference"
            assert log["current"]==("complete" if expected else "init_process_group")
            assert counts["optimizer_step"]==(2 if expected else 0)
            assert counts["model_construction"]==counts["optimizer_step"]
            assert counts["valid_targets"]==({"reference":11,"rank-0":10,"rank-1":1}[role] if expected else 0)
            runs[name][role]=dict(stage=log["current"],completed=counts)
            outputs.append(f'{role} {log["current"]} {counts["optimizer_step"]}')
    home=folder/"labs/73-sharded-training-state/results/reference-v1"
    manifest=read(home/"manifest.json")
    assert manifest["complete"] and not (home/"failure.json").exists()
    for name,info in manifest["artifacts"].items():
        assert (home/name).stat().st_size==info["bytes"] and digest(home/name)==info["sha256"]
    snapshot=read(home/"checkpoint.json")
    assert snapshot["step"]==3 and snapshot["world_size"]==2
    outputs.append("保存时的步号 3")
    specs={s["name"]:s for s in snapshot["parameter_specs"]}
    assert specs["E"]["aliases"]==["token_embedding.weight","output_head.weight"]
    indices=[]
    sizes=[]
    for i,shard in enumerate(snapshot["ranks"]):
        assert shard["rank"]==i and shard["parameters"].keys()==specs.keys()
        count=0
        for key,values in shard["parameters"].items():
            ids=values["indices"]
            assert ids==specs[key]["rank_valid_indices"][i]
            assert all(len(values[k])==len(ids) and all(map(isfinite,values[k])) for k in ("p","m","v"))
            count+=len(ids)
            indices.extend(ids)
        sizes.append(count)
        outputs.append(f"{i} {[count]*3}")
    assert sizes==[8,5] and sorted(indices)==list(range(13))
    return dict(completed=runs,step=3,per_owner=sizes,indices=indices,stdout=outputs)


def examples(archive):
    assert digest(archive)==PACK["sha256"]
    rows=reference()
    with TemporaryDirectory(prefix="恢复 位置 ") as tmp,ZipFile(archive) as z:
        assert z.testzip() is None
        assert z.namelist()==["training-systems/"+key for key in sorted(PACK["members"])]
        z.extractall(tmp)
        root=Path(tmp)/"training-systems"
        for name,h in PACK["members"].items():
            assert digest(root/name)==h
            if name!="START.txt":assert digest(ROOT/name)==h,name
        for name,source in listings().items():
            with (root/name).open("xb") as f:f.write(source.encode())
        def call(*args):
            r=subprocess.run(CMD+list(args),cwd=root,capture_output=True,check=True,timeout=30)
            assert not r.stderr
            return r.stdout.decode().splitlines()
        uninterrupted=call("resume_pair.py","save")
        assert uninterrupted==list(map(format_update,rows[0]["updates"]))
        ck=root/"step1.json"
        stored=read(ck)
        assert stored==dict(step=1,cursor=2,w=2,v=-4)
        original=digest(ck)
        comparison=call("resume_pair.py","compare")
        expected=[]
        for item in rows:
            expected.extend([item["label"],*map(format_update,item["updates"][1:])])
        assert comparison==expected and comparison[1:3]==uninterrupted[1:]
        repeat=subprocess.run(CMD+["resume_pair.py","save"],cwd=root,capture_output=True,timeout=30)
        assert repeat.returncode!=0 and b"FileExistsError" in repeat.stderr and digest(ck)==original
        checks=archives(root)
        assert call("read_boundary.py")==checks["stdout"]
        return dict(continuous=uninterrupted,restarted=comparison,stored=stored,refused_overwrite=True,
                    reports=checks,code={k:digest(root/k) for k in listings()})


if __name__=="__main__":
    assert __debug__
    result=dict(document=digest(DOC),runner=digest(Path(__file__)),python=sys.version.split()[0],
                manifest=digest(HERE/"part12-bundle.json"),archive=PACK["sha256"],members=len(PACK["members"]),
                paths=reference(),examples=examples(ROOT/PACK["archive"]),
                scope="独立有理数差分。临时目录中分别保存、重启读回并对照。Lab72/73 只读历史数据。没有新分布式训练、网络测量、DCP 调用或硬件计时。")
    write(Path(__file__).with_suffix(".json"),result)
    print(result["members"],result["examples"]["restarted"],result["examples"]["reports"]["stdout"])
