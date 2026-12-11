"""Generate new Gloo traces for the fixed masks. No download, no optimizer, CPU only."""
import argparse
from contextlib import nullcontext
from datetime import timedelta
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import torch
from torch import distributed as dist
from torch import multiprocessing as mp
from torch import nn
from torch.nn import functional as F

from rank_shares import NET,PLAN,RULES,SPEC,verify


class TwoLayers(nn.Module):
    def __init__(self):
        super().__init__()
        self.w=nn.Parameter(torch.tensor(NET["first_weight"],dtype=torch.float64))
        self.v=nn.Parameter(torch.tensor(NET["second_weight"],dtype=torch.float64))

    def forward(self,x):
        return torch.tanh(x@self.w)@self.v


def snapshot(net):
    return [x for p in net.parameters() for x in p.grad.detach().reshape(-1).tolist()]


def worker(rank,folder):
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    dist.init_process_group("gloo",init_method=(folder/"store").as_uri(),rank=rank,world_size=2,
                            timeout=timedelta(seconds=120))
    try:
        model=nn.parallel.DistributedDataParallel(TwoLayers(),broadcast_buffers=False)
        batches=SPEC["assignment"][rank]
        inputs=[torch.tensor(NET["inputs"][j],dtype=torch.float64) for j in batches]
        labels=[torch.tensor(NET["labels"][j]) for j in batches]
        cases={}
        skipped=[]
        for index in range(256):
            bits=format(index,"08b")
            flags=[torch.tensor([s=="1" for s in bits[2*j:2*j+2]]) for j in batches]
            sizes=[int(m.sum().item()) for m in flags]
            local=sum(sizes)
            stat=torch.tensor([local,sum(n>0 for n in sizes)],dtype=torch.int64)
            dist.all_reduce(stat,op=dist.ReduceOp.SUM)
            total,active=stat.tolist()
            if total==0:
                skipped.append(bits)
                continue
            rows={}
            for rule in RULES:
                model.zero_grad(set_to_none=True)
                subtotal=0.
                for i in range(2):
                    # Only the second backward synchronizes. Empty local sums are still connected.
                    with (model.no_sync() if i==0 else nullcontext()):
                        vectors=model(inputs[i])
                        terms=F.cross_entropy(vectors,labels[i],reduction="none")
                        value=terms[flags[i]].sum()
                        if rule=="positions":
                            value=value*2/total
                        elif rule=="batches":
                            value=value*2/(active*max(sizes[i],1))
                        else:
                            assert rule=="rank_mean_zero_if_empty"
                            value=value/max(local,1)
                        subtotal+=value.detach().item()
                        value.backward()
                        if i==0:
                            first=snapshot(model)
                grad=snapshot(model)
                report=torch.tensor(subtotal,dtype=torch.float64)
                dist.all_reduce(report,op=dist.ReduceOp.SUM)
                assert snapshot(model)==grad
                rows[rule]=dict(no_sync=first,local_loss=subtotal,grad=grad,loss=report.item()/2)
            cases[bits]=dict(valid=local,rules=rows)
        assert skipped==["00000000"]
        (folder/f"rank{rank}.json").write_text(json.dumps(cases,allow_nan=False),encoding="utf8")
    finally:
        dist.destroy_process_group()


def run(path):
    if path.exists():
        raise FileExistsError("Choose a new file")
    # Use the OS temporary directory for Gloo's file store, independent of the output path.
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        mp.spawn(worker,args=(folder,),nprocs=2,join=True)
        left,right=[json.loads((folder/f"rank{rank}.json").read_bytes()) for rank in range(2)]
        assert left.keys()==right.keys() and len(left)==255
        cases={}
        for bits,a in left.items():
            b=right[bits]
            rows={}
            for name in RULES:
                x,y=a["rules"][name],b["rules"][name]
                assert x["grad"]==y["grad"] and x["loss"]==y["loss"]
                rows[name]=dict(no_sync=[x["no_sync"],y["no_sync"]],local_loss=[x["local_loss"],y["local_loss"]],
                                grad=x["grad"],loss=x["loss"])
            cases[bits]=dict(valid=[a["valid"],b["valid"]],rules=rows)
        result=dict(plan=sha256(PLAN.read_bytes()).hexdigest(),torch=str(torch.__version__),backend="gloo",
                    world_size=2,device="cpu",dtype="float64",rank_agreement=True,optimizer_steps=0,
                    skipped=["00000000"],cases=cases)
        temp=folder/"checked.json"
        temp.write_bytes((json.dumps(result,allow_nan=False,separators=(",",":"))+"\n").encode())
        print(verify(temp))
        with path.open("xb") as out:
            out.write(temp.read_bytes())


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    run(parser.parse_args().out.resolve())
