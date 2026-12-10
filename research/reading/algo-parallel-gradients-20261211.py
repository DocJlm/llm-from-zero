"""Check where averaging and squaring occur with two real CPU Gloo ranks and a two-word model."""
from datetime import timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import torch
import torch.distributed as dist
import torch.multiprocessing as mp
from torch import nn
from torch.nn import functional as F

PARTITIONS = {"one_each":([0],[1]),"one_and_three":([0],[1,1,1]),"two_each":([0,1],[1,1]),"one_empty":([],[0,1,1])}


def inputs(labels):
    return torch.ones(len(labels),1,dtype=torch.float64),torch.tensor(labels,dtype=torch.long)


def gradients(model, labels, scale):
    x,y=inputs(labels)
    model.zero_grad(set_to_none=True)
    logits=model(x)
    loss=F.cross_entropy(logits,y,reduction="sum")
    (loss*scale).backward()
    return next(model.parameters()).grad.detach().flatten().clone()


def worker(rank, directory):
    torch.set_num_threads(1)
    path=Path(directory)
    dist.init_process_group("gloo",init_method=(path/"rendezvous").as_uri(),rank=rank,world_size=2,timeout=timedelta(seconds=60))
    try:
        model=nn.Linear(1,2,bias=False,dtype=torch.float64)
        with torch.no_grad():
            model.weight.zero_()
        wrapper=nn.parallel.DistributedDataParallel(model)
        baseline=nn.Linear(1,2,bias=False,dtype=torch.float64)
        baseline.load_state_dict(model.state_dict())
        rows={}
        for name, parts in PARTITIONS.items():
            labels=parts[rank]
            count=torch.tensor(len(labels),dtype=torch.long)
            dist.all_reduce(count,op=dist.ReduceOp.SUM)
            total=count.item()
            assert total==sum(map(len,parts))
            raw=None
            if all(parts):
                raw=gradients(wrapper,labels,1/len(labels)).tolist()
            weighted=gradients(wrapper,labels,dist.get_world_size()/total)
            expected=gradients(baseline,parts[0]+parts[1],1/total)
            torch.testing.assert_close(weighted,expected)
            squared=torch.zeros(2,dtype=torch.float64)
            for label in labels:
                squared+=gradients(baseline,[label],1.).square()
            dist.all_reduce(squared,op=dist.ReduceOp.SUM)
            squared/=total
            torch.testing.assert_close(squared,torch.full_like(squared,.25))
            rows[name]=dict(partition=parts,local_means_ddp=raw,weighted_ddp=weighted.tolist(),
                            full_batch=expected.tolist(),squared_global_gradient=weighted.square().tolist(),
                            mean_per_example_squared_gradient=squared.tolist())
        assert rows["one_and_three"]["local_means_ddp"]==[0.,0.]
        assert rows["one_and_three"]["weighted_ddp"]==rows["two_each"]["weighted_ddp"]==[.25,-.25]
        assert rows["two_each"]["local_means_ddp"]==[.25,-.25]
        assert rows["one_empty"]["local_means_ddp"] is None
        (path/f"rank-{rank}.json").write_text(json.dumps(rows,allow_nan=False),"utf8")
    finally:
        dist.destroy_process_group()


def run():
    with TemporaryDirectory() as directory:
        mp.spawn(worker,args=(directory,),nprocs=2,join=True)
        both=[json.loads((Path(directory)/f"rank-{rank}.json").read_bytes()) for rank in range(2)]
        assert both[0]==both[1]
        return dict(torch=torch.__version__,backend="gloo",world_size=2,device="cpu",ranks_agree=True,
                    cases=both[0],scope="Local gradients and reductions only. No GPU, bandwidth, speedup or task accuracy measurement.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    data=run()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(data,indent=2,allow_nan=False)+"\n").encode())
    print(data["cases"]["one_and_three"])
