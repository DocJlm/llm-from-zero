"""Follow tensor storage and the CUDA allocator across one fixed Lab72 update."""
import argparse
from contextlib import nullcontext
from datetime import timedelta
from hashlib import sha256
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import torch
import torch.distributed as dist
import torch.multiprocessing as mp

from model import Bigram, token_cross_entropy

HERE = Path(__file__).resolve().parent
CASES = {"A":"A_unequal_targets", "B":"B_empty_rank"}


def read(path):
    return json.loads(path.read_bytes())


def storage_bytes(tensors):
    seen = set()
    result = {"cpu":0, "cuda":0}
    for tensor in tensors:
        if tensor is None:
            continue
        storage = tensor.untyped_storage()
        key = (tensor.device, storage.data_ptr())
        if key not in seen:
            result[tensor.device.type] += storage.nbytes()
            seen.add(key)
    return result


def observe(stage, device, module=None, optimizer=None):
    parameters = list(module.parameters()) if module is not None else []
    states = [] if optimizer is None else [t for state in optimizer.state.values() for t in state.values()
                                          if isinstance(t, torch.Tensor)]
    allocator = None
    if device.type=="cuda":
        torch.cuda.synchronize(device)
        allocator = dict(allocated=torch.cuda.memory_allocated(device), reserved=torch.cuda.memory_reserved(device),
                         peak_allocated=torch.cuda.max_memory_allocated(device), peak_reserved=torch.cuda.max_memory_reserved(device))
    return dict(stage=stage, weights=storage_bytes(parameters), gradients=storage_bytes(p.grad for p in parameters),
                optimizer=storage_bytes(states), cuda_allocator=allocator)


def weight_blocks(module,device):
    blocks={block["address"]:block for segment in torch.cuda.memory_snapshot() if segment["device"]==device.index
            for block in segment["blocks"] if block["state"]=="active_allocated"}
    result={}
    for name,weight in module.named_parameters():
        storage=weight.untyped_storage()
        block=blocks[storage.data_ptr()]
        assert storage.nbytes()==block["requested_size"]<=block["size"]
        result[name]=dict(requested=block["requested_size"],block_bytes=block["size"])
    return result


def flat_original(reference, field, config):
    return [v for p in config["model"]["parameters_in_order"] for v in reference[field][p["name"]]["values"]]


def check(actual, expected, tolerance):
    errors=[]
    for value,target in zip(actual,expected,strict=True):
        if not math.isfinite(value) or abs(value-target)>tolerance["atol"]+tolerance["rtol"]*abs(target):
            raise ValueError(f"Coordinate differs: {value} against {target}")
        errors.append(abs(value-target))
    assert len(errors)==54
    return max(errors)


def step(rank, count, kind, opt, case, device):
    config=read(HERE/"config.json")
    reference_path=HERE/"results/reference-linux-v1"/f"reference-{CASES[case]}.json"
    reference=read(reference_path)
    definition=next(c for c in config["cases"] if c["id"]==CASES[case])
    if kind=="cuda":
        # Start the peak window after the context and (for two ranks) process group exist.
        torch.cuda.synchronize(device)
        torch.cuda.reset_peak_memory_stats(device)
    stages=[observe("baseline",device)]
    model=Bigram(offset=config["model"]["rank1_pre_ddp_offset"] if rank==1 else 0.).to(device)
    stages.append(observe("weights",device,model))
    if kind=="cuda" and torch.cuda.get_allocator_backend()=="native":
        stages[-1]["weight_blocks"]=weight_blocks(model,device)
    if count==2:
        options=dict(device_ids=[rank],output_device=rank) if kind=="cuda" else {}
        training=torch.nn.parallel.DistributedDataParallel(model,broadcast_buffers=False,gradient_as_bucket_view=False,**options)
    else:
        training=model
    lr=config["optimizer"]["lr"]
    if opt=="sgd":
        optimizer=torch.optim.SGD(training.parameters(),lr=lr,foreach=False)
    else:
        optimizer=torch.optim.AdamW(training.parameters(),lr=lr,betas=(.9,.999),eps=1e-8,weight_decay=0.,
                                    foreach=False,fused=False,capturable=False)
    stages.append(observe("optimizer_created",device,model,optimizer))
    rows=config["rows_in_full_batch_order"]
    masks=definition["masks_in_full_batch_order"]
    indices=[i for i,r in enumerate(rows) if count==1 or r["rank"]==rank]
    local_count=sum(sum(masks[i]) for i in indices)
    target_count=torch.tensor(local_count,device=device,dtype=torch.int64)
    if count==2:
        dist.all_reduce(target_count,op=dist.ReduceOp.SUM)
    total=target_count.item()
    assert total==definition["global_valid_targets"] and total>0
    groups=[[i] for i in indices] if count==2 else [indices]
    optimizer.zero_grad(set_to_none=True)
    for idx,group in enumerate(groups):
        x=torch.tensor([rows[i]["x"] for i in group],device=device,dtype=torch.long)
        y=torch.tensor([rows[i]["y"] for i in group],device=device,dtype=torch.long)
        mask=torch.tensor([masks[i] for i in group],device=device,dtype=torch.float64)
        context=training.no_sync() if count==2 and idx<len(groups)-1 else nullcontext()
        with context:
            logits=training(x)
            loss=(token_cross_entropy(logits,y)*mask).sum()*(count/total)
            stages.append(observe(f"forward_{idx+1}",device,model,optimizer))
            loss.backward()
        stages.append(observe(f"backward_{idx+1}",device,model,optimizer))
        del x,y,mask,logits,loss
    optimizer.step()
    stages.append(observe("updated",device,model,optimizer))
    # Transfer verification values after the final allocator observation.
    grads=[x for p in model.parameters() for x in p.grad.detach().cpu().flatten().tolist()]
    values=[x for p in model.parameters() for x in p.detach().cpu().flatten().tolist()]
    target_grads=flat_original(reference,"gradients",config)
    if opt=="sgd":
        targets=flat_original(reference,"updated_parameters",config)
    else:
        initial=flat_original(reference,"initial_before_ddp",config)
        targets=[p-lr*g/(abs(g)+1e-8) for p,g in zip(initial,target_grads,strict=True)]
    atol=config["comparison"]
    return dict(rank=rank,local_targets=local_count,global_targets=total,stages=stages,gradients=grads,updated=values,
                max_gradient_error=check(grads,target_grads,atol),max_update_error=check(values,targets,atol),
                reference_sha256=sha256(reference_path.read_bytes()).hexdigest())


def worker(rank, count, kind, opt, case, work):
    torch.set_num_threads(1)
    device=torch.device("cuda",rank) if kind=="cuda" else torch.device("cpu")
    if kind=="cuda":
        torch.cuda.set_device(device)
    if count==2:
        dist.init_process_group("nccl" if kind=="cuda" else "gloo",rank=rank,world_size=count,
                                init_method=(work/"rendezvous").as_uri(),timeout=timedelta(seconds=90))
    try:
        report=step(rank,count,kind,opt,case,device)
        (work/f"rank-{rank}.json").write_text(json.dumps(report,allow_nan=False),encoding="utf8")
    finally:
        if count==2:
            dist.destroy_process_group()


def experiment(kind,count,opt,case):
    if kind=="cuda" and torch.cuda.device_count()<count:
        raise RuntimeError(f"This run needs {count} visible CUDA device(s); found {torch.cuda.device_count()}.")
    if count==2 and kind=="cuda" and not dist.is_nccl_available():
        raise RuntimeError("The two-GPU exercise requires an NCCL-enabled PyTorch build.")
    if count==2 and kind=="cpu" and not dist.is_gloo_available():
        raise RuntimeError("The two-process CPU exercise requires Gloo.")
    with TemporaryDirectory() as directory:
        work=Path(directory)
        if count==2:
            mp.spawn(worker,args=(count,kind,opt,case,work),nprocs=count,join=True)
        else:
            worker(0,count,kind,opt,case,work)
        rows=[read(work/f"rank-{r}.json") for r in range(count)]
    for row in rows:
        assert row["gradients"]==rows[0]["gradients"] and row["updated"]==rows[0]["updated"]
    return dict(case=case,optimizer=opt,device=kind,world_size=count,torch=str(torch.__version__),
                cuda_runtime=torch.version.cuda,allocator_backend=torch.cuda.get_allocator_backend() if kind=="cuda" else None,
                scope="Tensor storage and per-rank allocator statistics for one update; no timing or whole-device peak.",ranks=rows)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions.")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device",choices=("cpu","cuda"),default="cpu")
    parser.add_argument("--ranks",type=int,choices=(1,2),default=1)
    parser.add_argument("--optimizer",choices=("sgd","adamw"),default="sgd")
    parser.add_argument("--case",choices=tuple(CASES),default="A")
    parser.add_argument("--output",type=Path,help="New JSON file for the full report.")
    args=parser.parse_args()
    if args.output and args.output.exists():
        parser.error("Choose a new output file.")
    report=experiment(args.device,args.ranks,args.optimizer,args.case)
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        with args.output.open("x",encoding="utf8") as handle:
            json.dump(report,handle,indent=2,allow_nan=False)
            handle.write("\n")
    for row in report["ranks"]:
        print(f"rank {row['rank']}: {row['local_targets']}/{row['global_targets']} targets")
        for s in row["stages"]:
            print(s["stage"],"weight",s["weights"],"grad",s["gradients"],"state",s["optimizer"],"allocator",s["cuda_allocator"])
        print("Maximum errors (gradient, update):",row["max_gradient_error"],row["max_update_error"])
