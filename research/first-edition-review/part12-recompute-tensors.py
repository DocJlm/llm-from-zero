"""Recheck the original Lab68 evidence, without importing the model or running any training."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess
import sys

import torch

from part17_reader_zip import ROOT, HERE, read, write, digest

LAB = ROOT/"labs/68-activation-recompute"
FOLDER = LAB/"results/reference-v1"
BASE = "51bbc925240b0de7bc78da83962c459085e0bac1"


def evidence():
    freeze = LAB/"results-freeze.json"
    pinned = subprocess.check_output(["git","show",BASE+":"+freeze.relative_to(ROOT).as_posix()], cwd=ROOT)
    assert pinned == freeze.read_bytes()
    frozen = read(freeze)
    for entry in frozen["executed_sources"]+frozen["results"]:
        file = ROOT/entry["path"]
        assert file.stat().st_size == entry["bytes"] and digest(file) == entry["sha256"]
    report = read(FOLDER/"report.json")
    assert report["complete"] and report["sources"] == frozen["executed_sources"]
    raw_files = {r["path"]:r["sha256"] for r in frozen["results"]}
    def get(name):
        file = FOLDER/(name+".pt")
        raw = file.read_bytes()
        assert report["saves"][name]["completed"]
        assert raw_files[file.relative_to(ROOT).as_posix()] == sha256(raw).hexdigest() == report["saves"][name]["sha256"]
        item = torch.load(BytesIO(raw),map_location="cpu",weights_only=True)
        assert item["sources"] == report["sources"] and item["config"] == report["config"]
        return item
    return get("initial")["state"],get("ordinary"),get("checkpoint"),raw_files


def octets(t):
    assert t.device.type == "cpu"
    return t.detach().contiguous().reshape(-1).view(torch.uint8)


def compare(left,right):
    pairs=[]
    def visit(x,y,path):
        assert type(x) is type(y),path
        if isinstance(x,torch.Tensor):
            assert x.shape == y.shape and x.dtype == y.dtype and x.device == y.device,path
            assert torch.isfinite(x).all() and torch.equal(x,y),path
            a,b = octets(x),octets(y)
            assert torch.equal(a,b),path
            pairs.append((path,x.numel(),a.numel()))
        elif isinstance(x,dict):
            assert set(x) == set(y),path
            for key in x:
                visit(x[key],y[key],path+"."+str(key))
        elif isinstance(x,(tuple,list)):
            assert len(x) == len(y),path
            for i,value in enumerate(x):
                visit(value,y[i],path+"."+str(i))
        else:
            assert x == y,path
    visit(left,right,"root")
    return dict(tensors=len(pairs),elements=sum(v for _,v,_ in pairs),
                logical_bytes=sum(v for _,_,v in pairs),equal_bytes=True)


def main():
    positive,negative = (torch.tensor([v],dtype=torch.float64) for v in (0.,-0.))
    assert torch.equal(positive,negative) and not torch.equal(octets(positive),octets(negative))
    initial,a,b,files = evidence()
    def pick(arm,stage,fields):
        return {k:arm[stage][k] for k in fields}
    checks={}
    for name,obj in [("ordinary",a),("checkpoint",b)]:
        checks["initial_"+name] = compare(initial,obj["initial_restored"])
        assert len(obj["after_update"]["optimizer"]["state"])==29
        assert all(float(v["step"])==1 for v in obj["after_update"]["optimizer"]["state"].values())
        assert any(not torch.equal(t,obj["after_update"]["model"][k]) for k,t in initial["model"].items())
        for stage in ("forward","after_backward","after_update"):
            compare(initial["cpu_rng"],obj[stage]["cpu_rng"])
    for label,phase,keys,n in [
            ("outputs","forward",["logits","loss"],2),
            ("gradients","after_backward",["gradients"],29),
            ("after_update","after_update",["model","optimizer","buffers"],118)]:
        checks[label]=compare(pick(a,phase,keys),pick(b,phase,keys))
        assert checks[label]["tensors"] == n
    assert checks["gradients"]["elements"] == 1936
    assert all(v.dtype == torch.float64 for v in a["after_backward"]["gradients"].values())
    return dict(python=sys.version.split()[0],torch=str(torch.__version__),runner=digest(Path(__file__)),
                source=BASE,files=files,signed_zero=dict(equal_values=True,equal_bytes=False),
                checks=checks,scope="核对原始文件摘要后只读三个本项目 PT。比较同类型、同形状张量按逻辑次序连续化后的元素字节，未比较文件布局、历史内存别名或设备峰值。未执行模型、求导或更新。")


if __name__=="__main__":
    assert __debug__
    result=main()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["python"],result["torch"],result["checks"])
