"""Compare full-batch and two-replica gradients before clipping, on CPU in FP64."""
import argparse
from contextlib import nullcontext
from datetime import timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import torch
from torch import distributed as dist
from torch.nn.parallel import DistributedDataParallel as DDP
from torch.multiprocessing import spawn
from infilling import PLAN, PLAN_ID, Model, batch, objective, setup
from short_train import digest, fingerprint


def flattened(model):
    return torch.cat([p.grad.detach().flatten() for p in model.parameters()])


def worker(rank, directory):
    setup()
    dist.init_process_group("gloo",init_method=(directory/"store").as_uri(),
                            world_size=2,rank=rank,timeout=timedelta(seconds=120))
    try:
        rows = []
        for track in PLAN["tracks"]:
            torch.manual_seed(17)
            model = Model(track).double()
            parallel = DDP(model, broadcast_buffers=False)
            for index, expected in enumerate(PLAN["windows"]):
                ids = list(range(4*index,4*index+4))
                local_ids = ids[rank*2:rank*2+2]
                local = [batch([j],left=track=="left") for j in local_ids]
                sizes = torch.zeros(2,dtype=torch.long)
                sizes[rank] = sum(int((t[1]!=-100).sum()) for t in local)
                dist.all_reduce(sizes)
                total = int(sizes.sum())
                assert expected == total and min(sizes) > 0
                if rank == 0:
                    # Separate reference model, one forward on four padded sequences.
                    reference = Model(track).double()
                    reference.load_state_dict(model.state_dict())
                    full = batch(ids,left=track=="left")
                    (objective(reference,full)/total).backward()
                    truth = flattened(reference)
                    record = dict(track=track,window=index+1,local_targets=sizes.tolist(),
                                  elements=truth.numel(),reference=fingerprint(truth))
                for rule in ("global","local"):
                    parallel.zero_grad(set_to_none=True)
                    factor = 2/total if rule=="global" else 1/int(sizes[rank])
                    for j,one in enumerate(local):
                        with (parallel.no_sync() if j==0 else nullcontext()):
                            (objective(parallel,one)*factor).backward()
                    got = flattened(parallel)
                    remote = got.clone()
                    dist.broadcast(remote,src=0)
                    assert torch.equal(remote,got)
                    if rank == 0:
                        delta = got-truth
                        err = delta.abs().max().item()
                        assert (err < 1e-10) == (rule=="global" or sizes[0].item()==sizes[1].item())
                        record[rule] = dict(max_abs=err,l2=delta.norm().item(),sha256=fingerprint(got))
                if rank == 0:
                    rows.append(record)
        dist.barrier()
        if rank == 0:
            (directory/"rows.json").write_text(json.dumps(rows,allow_nan=False),encoding="utf8")
    finally:
        dist.destroy_process_group()


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    if args.out.exists():
        parser.error("Use a new output file")
    with TemporaryDirectory() as directory:
        path = Path(directory).resolve()
        spawn(worker,args=(path,),nprocs=2,join=True)
        rows=json.loads((path/"rows.json").read_bytes())
    assert len(rows)==40
    result = dict(torch=str(torch.__version__),script=digest(Path(__file__)),plan=PLAN_ID,
                  ranks=2,backend="gloo",dtype="float64",seed=17,updates=0,rows=rows,
                  scope="All windows use the same initial parameters within a track. Unequal batches are a deliberate negative control.")
    with args.out.open("xb") as out:
        out.write((json.dumps(result,allow_nan=False,indent=2)+"\n").encode())
    print(len(rows),max(v["global"]["max_abs"] for v in rows),sum(v["local"]["max_abs"]>1e-10 for v in rows))
