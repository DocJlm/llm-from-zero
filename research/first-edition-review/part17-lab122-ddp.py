"""Exercise the fixed Lab122 denominator with real CPU collectives. No optimizer or weights."""
import argparse
from contextlib import ExitStack
from datetime import timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

from part17_reader_zip import ROOT, digest, read, write

LAB = ROOT/"labs/122-capability-project"
SCRIPT = Path(__file__).resolve()
LOCK = ROOT/"research/capability-project-public-intake-v1/unequal-rank-inputs.json"


def verify():
    for row in read(LOCK):
        assert digest(ROOT/row["path"]) == row["sha256"]
    return {k:digest(LAB/k) for k in ["public_steps_v1.py","task_v1.py","test_public_foundations_v1.py",
                                      "public_protocol_v1.py","public_model_v1.py"]}


def worker(args):
    sys.path.insert(0,str(LAB))
    if args.torch_site:
        sys.path.insert(0,str(args.torch_site))
    import torch
    import numpy
    import transformers
    from torch import distributed as dist
    from torch.nn.parallel import DistributedDataParallel as DDP
    from test_public_foundations_v1 import tiny, fixtures
    from public_steps_v1 import loss_sum, rank_rows, backward_global_update

    if args.torch_site:
        assert Path(torch.__file__).resolve().is_relative_to(args.torch_site.resolve())
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    rank = args.rank
    env = dict(python=platform.python_version(), platform=platform.system(), numpy=numpy.__version__,
               transformers=transformers.__version__, torch=str(torch.__version__), threads=torch.get_num_threads())

    def fingerprint(items):
        h = sha256()
        for k,v in items:
            assert torch.isfinite(v).all()
            h.update(str((k,tuple(v.shape),str(v.dtype))).encode())
            h.update(v.detach().contiguous().numpy().tobytes())
        return h.hexdigest()

    def gradients(model):
        return {k:p.grad.detach().clone() for k,p in model.named_parameters()}

    def trial(batch, unequal):
        if unequal:
            for i,row in enumerate(batch):
                row["labels"][-3] = 7 if i%4 == 0 else -100
                row["target_tokens"] = sum(t != -100 for t in row["labels"])
        local = rank_rows(batch,rank,2)
        local_targets = sum(r["target_tokens"] for r in local)
        assert local_targets == ([20,16] if unequal else [19,19])[rank]
        gold = tiny()
        assert sum(p.numel() for p in gold.parameters()) == 22720
        start = fingerprint(gold.named_parameters())
        loss,n = loss_sum(gold,batch,pad_id=127)
        assert n == (36 if unequal else 38)
        (loss/n).backward()
        reference = gradients(gold)

        def check(model):
            assert start == fingerprint(model.named_parameters())
            g = gradients(model)
            assert g.keys()==reference.keys()
            errors = {k:float((v-reference[k]).abs().max()) for k,v in g.items()}
            bad = [k for k,v in g.items() if not torch.allclose(v,reference[k],atol=2e-5,rtol=2e-4)]
            return dict(gradient=fingerprint(g.items()), max_error=max(errors.values()),
                        worst=max(errors,key=errors.get), failed=bad, parameters=len(g))

        good = DDP(tiny(),broadcast_buffers=False)
        info = backward_global_update(good,batch,rank,2,"cpu",pad_id=127)
        assert (info["local_target_tokens"],info["global_target_tokens"],info["local_examples"]) == (local_targets,n,8)
        adjusted = check(good.module)
        # Hold the examples, microbatches and synchronization schedule fixed. Only change the denominator.
        wrong = DDP(tiny(),broadcast_buffers=False)
        from contextlib import nullcontext
        for i,row in enumerate(local):
            with wrong.no_sync() if i < len(local)-1 else nullcontext():
                term,_ = loss_sum(wrong,[row],pad_id=127)
                (term/local_targets).backward()
        mean = check(wrong.module)
        return dict(initial=start,reference=fingerprint(reference.items()),ids=[r["id"] for r in local],
                    local=info,adjusted=adjusted,local_mean=mean,backwards=17)

    dist.init_process_group("gloo",init_method=args.store,rank=rank,world_size=2,timeout=timedelta(seconds=180))
    try:
        result = dict(rank=rank,environment=env,balanced=trial(fixtures(),False),unequal=trial(fixtures(),True))
        write(args.out/f"rank-{rank}.json",result)
    finally:
        dist.destroy_process_group()


def launch(args):
    before = verify()
    out = args.out.resolve()
    out.mkdir(parents=True)
    env = dict(os.environ,HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",CUDA_VISIBLE_DEVICES="",
               OMP_NUM_THREADS="1",MKL_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1")
    for k in ("GLOO_SOCKET_IFNAME","GLOO_DEVICE_TRANSPORT","GLOO_SOCKET_FAMILY"):
        env.pop(k,None)
    jobs = []
    with TemporaryDirectory() as temp, ExitStack() as stack:
        try:
            common = [sys.executable,"-E","-B","-X","utf8",SCRIPT,"--out",out,
                      "--store",(Path(temp)/"store").as_uri()]
            if args.torch_site:
                common += ["--torch-site",args.torch_site.resolve()]
            deadline = monotonic()+480
            for rank in range(2):
                log = stack.enter_context((out/f"rank-{rank}.log").open("xb"))
                jobs.append(subprocess.Popen(common+["--rank",str(rank)],env=env,stdout=log,stderr=subprocess.STDOUT))
            for job in jobs:
                job.wait(timeout=max(1,deadline-monotonic()))
        finally:
            for job in jobs:
                if job.poll() is None:
                    job.kill()
                job.wait()
            codes = [job.returncode for job in jobs]
            write(out/"exits.json",codes)
    assert codes == [0,0],codes
    rows = [read(out/f"rank-{r}.json") for r in range(2)]
    assert rows[0]["environment"]==rows[1]["environment"] and [r["rank"] for r in rows]==[0,1]
    for name in ["balanced","unequal"]:
        a,b = [r[name] for r in rows]
        assert all(a[k]==b[k] for k in ["initial","reference","adjusted","local_mean"])
        assert len(set(a["ids"]+b["ids"]))==16
        assert not a["adjusted"]["failed"]
        assert bool(a["local_mean"]["failed"]) == (name=="unequal")
        if name=="unequal":
            assert a["local_mean"]["max_error"]>1e-5
        print(name,a["adjusted"]["max_error"],a["local_mean"]["max_error"])
    assert verify()==before
    write(out/"inspection.json",dict(passed=True,inputs=before,original_lock=digest(LOCK),runner=digest(SCRIPT),
                                    cpu_engineering=True,backend="gloo",world_size=2,exits=codes,records=rows,
                                    atol=2e-5,rtol=2e-4,total_backward_calls=68,updates=0,
                                    pretrained=False,gpu=False,torch_site_override=bool(args.torch_site),
                                    logs=[digest(out/f"rank-{r}.log") for r in range(2)]))


if __name__=="__main__":
    if not __debug__:
        raise ValueError("assertions required")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--torch-site",type=Path)
    parser.add_argument("--rank",type=int,choices=[0,1])
    parser.add_argument("--store")
    args=parser.parse_args()
    if args.rank is None:
        launch(args)
    else:
        worker(args)
