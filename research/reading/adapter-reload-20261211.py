"""Check physical files and outcomes without importing the collection or replay functions."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
from itertools import product
from pathlib import Path
import json
import math
import struct
import torch

ROOT=Path(__file__).resolve().parents[2]
LAB=ROOT/"labs/117-replication-target/adapter-reload"
FILES=ROOT/".references/adapter-reload-20261211/first"
PIN="72761c30fd37ebc2ae224c0710c1db40735d00b94d534b909b9eaa1c75b0f433"


def h(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def array(value,dtype):
    return torch.tensor([[float(v) for v in row] for row in value],dtype=dtype)


def plus_delta(data,n,dtype,wrong):
    # Form the matrix explicitly, then multiply. The reader instead computes B(Ax).
    def f(v):
        if dtype==torch.float32:
            return struct.unpack("f",struct.pack("f",float(v)))[0]
        return float(v)
    F=Fraction
    out=[]
    for x in data["X"]:
        vec=[]
        for j,row in enumerate(data["W"]):
            total=F(data["bias"][j])
            for k,value in enumerate(row):
                update=sum(F(b)*F(a[k]) for b,a in zip(data["B"][j],data["A"],strict=True))
                total+=F(x[k])*(F(value)+int(wrong and j==k==0)+n*F(data["alpha"],data["rank"])*update)
            vec.append(f(total))
        out.append(vec)
    return out


def verify():
    assert h(LAB/"results.json")==h(FILES/"results.json")==PIN
    plan=read(LAB/"plan.json")
    report=read(LAB/"results.json")
    assert h(LAB/"collect.py")==report["collector"] and h(LAB/"plan.json")==report["plan"]
    assert h(LAB.parent/"probe-null-direction.json")==report["challenge"]
    files=[]
    matches=Counter()
    failures=[]
    table=[]
    aliases=[]
    signatures=set()
    obs=0
    for i,group in enumerate(report["groups"]):
        case=group["case"]
        key=(case["fixture"],case["dtype"],case["fan_in_fan_out"],case["merge_weights"],case["save_mode"])
        assert key not in signatures
        signatures.add(key)
        source=case["save_mode"]=="eval" and case["merge_weights"]
        folder=FILES/str(i)
        assert read(folder/"group.json")==group
        f=deepcopy(plan["fixtures"]["simple"])
        if case["fixture"]=="zero":
            f["B"]=[["0"]]
        if case["fixture"]=="challenge":
            f=read(LAB.parent/"probe-null-direction.json")
        dtype=getattr(torch,case["dtype"])
        w,a,b=(array(f[k],dtype) for k in ("W","A","B"))
        base=w.clone()
        bias=torch.tensor(list(map(float,f["bias"])),dtype=dtype)
        if source:
            w.add_(torch.mm(b,a),alpha=f["alpha"]/f["rank"])
        physical=w.T if case["fan_in_fan_out"] else w
        expected=dict(weight=physical,bias=bias,lora_A=a,lora_B=b)
        saved_weight=None
        for name,run in group["runs"].items():
            p=folder/(name+".pt")
            files.append(dict(file=p.relative_to(FILES).as_posix(),sha256=h(p),bytes=p.stat().st_size))
            state=torch.load(BytesIO(p.read_bytes()),map_location="cpu",weights_only=True)
            want={"full":expected,"dense":dict(weight=w,bias=bias),"adapter":dict(lora_A=a,lora_B=b),
                  "wrong":dict(lora_A=a,lora_B=b)}[name]
            assert sorted(state)==sorted(want)
            if name=="full":
                saved_weight=state["weight"]
            for k,t in state.items():
                assert t.dtype==dtype and t.shape==want[k].shape
                torch.testing.assert_close(t,want[k],**plan["tolerance"][case["dtype"]])
            paths={"full":1+int(source),"adapter":1,"wrong":1,"dense":int(source)}
            normal=plus_delta(f,1,dtype,False)
            predicted=plus_delta(f,paths[name],dtype,name=="wrong")
            def tests(y,target):
                tol=plan["tolerance"][case["dtype"]]
                return [[math.isfinite(a) and abs(a-b)<=tol["atol"]+tol["rtol"]*abs(b)
                         for a,b in zip(v,z,strict=True)] for v,z in zip(y,target,strict=True)]
            def agrees(y,ref):
                return all(all(row) for row in tests(y,ref))
            assert agrees(group["source"],normal)
            checks=[]
            for item in run["observations"]:
                obs+=1
                assert tests(item["output"],normal)==item["within"]
                assert agrees(item["output"],predicted)
                checks.append(agrees(item["output"],normal))
            assert len(checks)==5 and len(set(checks))==1
            matches[name]+=int(checks[0])
            if not checks[0] and name=="full":
                failures.append(i)
            if case["dtype"]=="float64" and not case["fan_in_fan_out"]:
                table.append(dict(id=i,fixture=key[0],mode=key[-1],enabled=key[-2],path=name,
                                  saved=sorted(state),missing=run["missing"],strict=run["strict"],
                                  output=run["observations"][0]["output"],target=normal,ok=checks[0]))
        if key[0]=="simple" and key[1]=="float64" and not key[2]:
            assert torch.equal(saved_weight,w)
            aliases.append(dict(id=i,before=base.tolist(),file=saved_weight.tolist(),changed=group["live_changed"],
                                shared=group["shares_storage"],clone=group["clone_unchanged"]))
    assert signatures==set(product(*plan["grid"].values())) and obs==960 and len(files)==192
    assert matches==dict(full=40,wrong=0,adapter=48,dense=24)
    result=dict(input=PIN,checker=h(Path(__file__)),version=str(torch.__version__),matches=dict(matches),
                full_mismatches=failures,observations=obs,files=files)
    return result,dict(runs=table,aliases=aliases)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    result,data=verify()
    for dest,content in [(Path(__file__).with_suffix(".json"),result),(ROOT/"docs/.vitepress/theme/data/adapter-reload.json",data)]:
        dest.write_bytes((json.dumps(content,indent=2,allow_nan=False)+"\n").encode())
    print(result["matches"],result["full_mismatches"],len(result["files"]),len(data["runs"]))
