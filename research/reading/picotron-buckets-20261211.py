"""Run reviewed Picotron gradient buckets on two Gloo ranks using the book's tiny network."""
import ast
import contextlib
from datetime import timedelta
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from typing import List

import torch
from torch import nn
from torch.autograd import Variable
import torch.distributed as dist
import torch.multiprocessing as mp
from torch.nn import functional as F

ROOT=Path(__file__).resolve().parents[2]
MANIFEST=ROOT/"research/manifests/picotron-buckets-20261211.json"
SOURCE=json.loads(MANIFEST.read_bytes())
sys.path.insert(0,str(ROOT/"labs/193-microbatch-reduction"))
import step_math as lab


def original(name, nodes, env):
    item=SOURCE["files"][name]
    raw=(ROOT/SOURCE["source_root"]/item["local"]).read_bytes()
    assert sha256(raw).hexdigest()==item["sha256"]
    selected=[n for n in ast.parse(raw).body if getattr(n,"name",None) in nodes]
    assert len(selected)==len(nodes)
    exec(compile(ast.Module(body=selected,type_ignores=[]),name,"exec"),env)


class Tiny(nn.Module):
    def __init__(self,net):
        super().__init__()
        self.w=nn.Parameter(torch.tensor(net["first_weight"],dtype=torch.float64))
        self.v=nn.Parameter(torch.tensor(net["second_weight"],dtype=torch.float64))

    def forward(self,x):
        return torch.tanh(x@self.w)@self.v


def reference(net,mask,rule,rank):
    total=sum(map(sum,mask))
    active=sum(map(any,mask))
    local=sum(map(sum,mask[2*rank:2*rank+2]))
    loss=0.0
    gradients=[0.0]*12
    for j in range(2*rank,2*rank+2):
        n=sum(mask[j])
        if n==0:
            continue
        single=[[0,0] for _ in mask]
        single[j]=mask[j]
        value,g=lab.first(net,single,"positions")
        k={"positions":2*n/total,"batches":2/active,"rank_mean_zero_if_empty":n/local}[rule]
        loss+=k*value
        gradients=[x+k*y for x,y in zip(gradients,g)]
    return loss,gradients


def run_rank(rank,store,folder):
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    dist.init_process_group("gloo",init_method=store,rank=rank,world_size=2,timeout=timedelta(seconds=120))
    try:
        net,_=lab.load()
        pg=SimpleNamespace(cp_dp_group=dist.group.WORLD,cp_dp_world_size=2,pp_is_last_stage=True)
        env=dict(torch=torch,nn=nn,dist=dist,Variable=Variable,contextlib=contextlib,List=List,
                 pgm=SimpleNamespace(process_group_manager=pg))
        original("bucket.py",{"Bucket","BucketManager"},env)
        original("data_parallel.py",{"DataParallelBucket"},env)
        original("utils.py",{"average_loss_across_dp_cp_ranks"},env)
        results=[]
        for dtype in (torch.float64,torch.float32):
            for layout in SOURCE["layout"]:
                # In the pinned code cap_mb is converted to elements using an FP32/16 branch.
                # Pass a controlled element threshold through that interface and check actual sizes.
                cap=25 if layout=="one" else 6*4/(1024*1024)
                model=env["DataParallelBucket"](Tiny(net),bucket_cap_mb=cap,grad_type=dtype)
                buckets=model.bucket_manager.buckets
                sizes=[b.grad_data.numel() for b in buckets]
                assert sizes==([12] if layout=="one" else [6,6])
                for bits in SOURCE["masks"]:
                    mask=lab.unpack(bits)
                    rows=range(2*rank,2*rank+2)
                    local=sum(sum(mask[j]) for j in rows)
                    stat=torch.tensor([local,sum(any(mask[j]) for j in rows)],dtype=torch.int64)
                    dist.all_reduce(stat)
                    total,active=stat.tolist()
                    assert total==sum(map(sum,mask)) and active==sum(map(any,mask))
                    for rule in SOURCE["rules"]:
                        model.zero_grad(set_to_none=True)
                        model.reset()
                        assert all(b.handle is None and not b.grad_data.any() for b in buckets)
                        local_loss=0.
                        for index,j in enumerate(rows):
                            with model.no_sync() if index==0 else contextlib.nullcontext():
                                x=torch.tensor(net["inputs"][j],dtype=torch.float64)
                                logits=model(x)
                                y=torch.tensor([y if bit else -100 for y,bit in zip(net["labels"][j],mask[j])])
                                subtotal=F.cross_entropy(logits,y,reduction="sum",ignore_index=-100)
                                factor={"positions":2/total,"batches":2/(active*max(1,sum(mask[j]))),
                                        "rank_mean_zero_if_empty":1/max(1,local)}[rule]
                                loss=subtotal*factor
                                loss.backward()
                                local_loss+=loss.item()
                                if index==0:
                                    assert all(b.handle is None for b in buckets)
                                    assert all(p.grad is None for p in model.parameters())
                                    initial=lab.flat([p.main_grad.tolist() for p in model.parameters()])
                        assert all(b.handle is not None and b.handle.is_completed() for b in buckets)
                        g=lab.flat([p.grad.tolist() for p in model.parameters()])
                        log=env["average_loss_across_dp_cp_ranks"](local_loss,"cpu")
                        assert g==lab.flat([p.grad.tolist() for p in model.parameters()])
                        refs=[reference(net,mask,rule,i) for i in range(2)]
                        expected=[(x+y)/2 for x,y in zip(refs[0][1],refs[1][1])]
                        error=max(abs(x-y) for x,y in zip(expected,g,strict=True))
                        assert error<(2e-14 if dtype==torch.float64 else 2e-7)
                        assert abs(log-sum(row[0] for row in refs)/2)<2e-7
                        assert abs(local_loss-refs[rank][0])<1e-14
                        results.append(dict(dtype=str(dtype),sizes=sizes,bits=bits,rule=rule,valid=local,
                                            unsynced=initial,local_loss=local_loss,log=log,grad=g,error=error))
        (folder/f"rank{rank}.json").write_text(json.dumps(results,allow_nan=False),encoding="utf8")
    finally:
        dist.destroy_process_group()


def run():
    assert torch.__version__=="2.7.1+cpu"
    with TemporaryDirectory() as tmp:
        work=Path(tmp)
        mp.spawn(run_rank,args=((work/"store").as_uri(),work),nprocs=2,join=True)
        left,right=[json.loads((work/f"rank{i}.json").read_bytes()) for i in range(2)]
    assert len(left)==len(right)==60
    net,_=lab.load()
    combined=[]
    for a,b in zip(left,right,strict=True):
        row={}
        for name in ("valid","unsynced","local_loss"):
            row[name]=[a.pop(name),b.pop(name)]
        assert a==b
        if a["rule"]!="rank_mean_zero_if_empty":
            val,grad=lab.first(net,lab.unpack(a["bits"]),a["rule"])
            assert abs(val-a["log"])<2e-7
            assert max(abs(x-y) for x,y in zip(grad,a["grad"],strict=True))<(2e-14 if a["dtype"]=="torch.float64" else 2e-7)
        combined.append(dict(**a,**row))
    for j in (0,30):
        for single,double in zip(combined[j:j+15],combined[j+15:j+30]):
            assert single["grad"]==double["grad"]
    return dict(plan=lab.digest(MANIFEST),network=lab.digest(lab.BASE),torch=str(torch.__version__),
                python=platform.python_version(),backend="gloo",world_size=2,device="cpu",
                rows=combined,summary={dtype:max(r["error"] for r in combined if r["dtype"]==dtype)
                                      for dtype in ("torch.float64","torch.float32")})


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    report=run()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,indent=2,allow_nan=False)+"\n").encode())
    print(report["summary"],len(report["rows"]))
