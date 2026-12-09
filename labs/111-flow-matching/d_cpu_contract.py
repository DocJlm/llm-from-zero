"""Lab111 CPU-full input and operator gates. No training or sampling of a learned model."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import shutil
import sys
import time
import traceback

import numpy as np
import scipy
from scipy.optimize import linear_sum_assignment
import torch

import b_materials as pop

LAB = Path(__file__).resolve().parent
ROOT = LAB.parents[1]
MATERIAL = LAB/"results/materials-first-v1"
OTHER = ROOT/"labs/110-diffusion-transformer"
sys.path.append(str(OTHER))
import d_cpu_environment as ops

ENV = "D:env/B/cpu-full"
INPUTS = "D:inputs/cpu-full"
LOCK = "requirements-cpu-win-py312.txt"
SPLITS = {"dev":1024, "test":4096}


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path, obj):
    raw = (json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def check(records):
    for rec in records:
        path = ROOT/rec["path"]
        if path.stat().st_size != rec["bytes"] or sha(path) != rec["sha256"]:
            raise ValueError("Changed source or material: "+rec["path"])


def materials():
    for name in ("b","d"):
        adopted = read(LAB/(name+"-adopted-v1.json"))
        check(adopted["specifications"]+adopted["evidence"])
    assert any(x["path"].endswith("B_NUMERIC_DETAILS_V2.md")
               for x in read(LAB/"b-adopted-v1.json")["specifications"])
    check(read(LAB/"d-bindings-v1.json")["adopted_sources"])
    check(read(LAB/"b-contract-v1.json")["bindings"])
    report = read(MATERIAL/"report.json")
    assert report["passed"]
    check(report["files"]+report["inputs"]+report["image_reuse"])
    paths = [LAB/k for k in ("b-adopted-v1.json","d-adopted-v1.json","b_materials.py",LOCK)]
    paths += [OTHER/k for k in ("d_cpu_environment.py","b_inputs.py","b_models.py","b_probe.py",LOCK)]
    paths.append(Path(__file__).resolve())
    return {p.relative_to(ROOT).as_posix():sha(p) for p in paths}


def identity(shared_wheels, wheels):
    if not __debug__ or sys.platform != "win32":
        raise RuntimeError("Use pinned Windows x64 interpreter without optimization")
    controls = ops.configure()
    versions = ops.environment(shared_wheels)
    line, = [line for line in (LAB/LOCK).read_text("utf8").splitlines() if line.startswith("scipy @ ")]
    url, expected = line.split(" @ ")[1].split(" --hash=sha256:")
    path = wheels/url.rsplit("/",1)[1]
    assert scipy.__version__=="1.16.3" and sha(path)==expected and torch.version.cuda is None
    versions["packages"]["scipy"]=dict(version=scipy.__version__,filename=path.name,sha256=expected)
    versions["scipy_assignment_binary"] = sha(Path(sys.modules[linear_sum_assignment.__module__].__file__))
    versions["numpy_binary"] = sha(Path(np.core._multiarray_umath.__file__))
    versions["limits"] = {k:os.environ[k] for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")}
    assert set(versions["limits"].values())=={"1"} and versions["threads"]==versions["interop"]==1
    return dict(profile="cpu-full", world=1, sources=materials(), environment=versions, controls=controls)


def now():
    return datetime.now(timezone.utc).isoformat()


def committed(folder, name):
    marker = read(folder/"COMMITTED.json")
    assert marker["id"]==name and marker["manifest"]==sha(folder/"manifest.json")
    files = read(folder/"manifest.json")
    assert set(files)=={p.name for p in folder.iterdir()}-{"COMMITTED.json","manifest.json"}
    for filename,meta in files.items():
        path=folder/filename
        assert sha(path)==meta["sha256"] and path.stat().st_size==meta["bytes"]
    assert read(folder/"result.json")["status"]=="completed"
    return sha(folder/"COMMITTED.json")


class Attempt:
    def __init__(self, folder, job, inputs, payload):
        self.path = folder
        folder.mkdir(parents=True,exist_ok=False)
        self.start = time.monotonic()
        self.result = dict(id=job["id"], started=now(), status="running", network_calls=0, optimizer_updates=0)
        self.cap = int(ops.memory()["available_system_bytes"]*.8)
        self.required = math.ceil(1.25*(payload+512*2**20))+2*2**30
        self.peak = 0
        save(folder/"plan.json",job)
        save(folder/"identity.json",inputs)
        save(folder/"limits.json",dict(ram_bytes=self.cap,disk_bytes=self.required,payload_budget=payload,seconds=3600))

    def event(self, stage, **fields):
        mem=ops.memory()
        self.peak=max(self.peak,mem["process_peak_bytes"])
        seconds=time.monotonic()-self.start
        free=shutil.disk_usage(self.path).free
        entry=dict(stage=stage,seconds=seconds,free_bytes=free,**mem,
                   sampled_node_bytes=mem["rank0_working_set_bytes"],gpu_reserved=None,gpu_allocated=None,**fields)
        with (self.path/"rank0.jsonl").open("a",encoding="utf8",newline="\n") as f:
            f.write(json.dumps(entry,allow_nan=False)+"\n")
        if seconds>=3600 or free<self.required or self.peak>self.cap or mem["available_system_bytes"]<self.cap//4:
            raise TimeoutError("Wall, RAM or disk reserve reached at "+stage)

    def __enter__(self):
        return self

    def __exit__(self, kind, exc, tb):
        status="completed"
        if kind is not None:
            status="interrupted" if issubclass(kind,TimeoutError) else "failed"
            self.result["traceback"]="".join(traceback.format_exception(kind,exc,tb))
        self.result.update(status=status,ended=now(),seconds=time.monotonic()-self.start,observed_process_peak=self.peak)
        save(self.path/"result.json",self.result)
        files={}
        for path in sorted(self.path.iterdir()):
            meta=dict(bytes=path.stat().st_size,sha256=sha(path))
            if path.suffix==".npy":
                arr=np.load(path,allow_pickle=False)
                meta.update(dtype=str(arr.dtype),shape=list(arr.shape))
            files[path.name]=meta
        save(self.path/"manifest.json",files)
        if status=="completed":
            temp=self.path/"commit.tmp"
            save(temp,dict(id=self.result["id"],manifest=sha(self.path/"manifest.json")))
            temp.replace(self.path/"COMMITTED.json")
        print(self.result["id"],status,round(self.result["seconds"],2),flush=True)
        return False


def environment_gate(run):
    run.event("before_operators")
    reports=[]
    for repeat in range(2):
        fixed=ops.operator_probe(24,1)
        gen=torch.Generator().manual_seed(101)
        x=torch.randn(64,19,generator=gen)
        w=torch.randn(64,19,generator=gen,requires_grad=True)
        y=torch.nn.functional.silu(torch.nn.functional.linear(x,w))
        y.square().mean().backward()
        assert y.isfinite().all() and w.grad.isfinite().all() and w.grad.count_nonzero()
        reports.append(dict(image=fixed,vector_output=ops.tensor_sha(y),vector_gradient=ops.tensor_sha(w.grad)))
        run.event("fp32_repeat",index=repeat)
    assert reports[0]==reports[1]
    save(run.path/"operators.json",reports)
    run.result.update(fp32=True, deterministic_probed_operations=True, communication="not applicable, W=1",
                      amp=None,weights_loaded=False, capabilities_scope="CPU FP32 only. No training profile.")


def key_hash(key):
    return sha256(key.encode("utf8")).digest()


def time_checks():
    total=0
    for a,b in ((0.,1.),(.02,.98)):
        lo,hi=np.float32(a),np.float32(b)
        grid32=lambda v: bool(lo<=v<=hi)
        assert not grid32(np.nextafter(lo,np.float32(-1))) and not grid32(np.nextafter(hi,np.float32(2)))
        for n in (1,2,4,8,16,32,64,128,256):
            grid=[a+(b-a)*i/n for i in range(n+1)]
            grid[0],grid[-1]=a,b
            for left,right in zip(grid[:-1],grid[1:],strict=True):
                for c in (0.,1/3,.5,2/3,1.):
                    t=left if c==0 else (right if c==1 else (1-c)*left+c*right)
                    assert a<=t<=b and grid32(np.float32(t))
                    total+=1
    assert float(lo)<.02 and float(hi)>.98
    return dict(stages=total, rejected_adjacent_outside=4, accepted_bridge_FP32=[float(lo),float(hi)])


def inputs_gate(run):
    run.event("before_inputs")
    selected=[r for r in read(LAB/"d-profiles-v1.json")["training_profiles"] if r["environment"]==ENV]
    assert len(selected)==29 and all((r["world"],r["microbatch"],r["accumulation"])==
        (1,24 if r["dataset"]=="IMG" else 64,1) for r in selected)
    arrays=0
    sources=[]
    for dist in read(LAB/"b-inputs-v1.json")["distributions"]:
        tag=dist["id"]
        folder=MATERIAL/tag
        for spec in read(LAB/"b-inputs-v1.json")["material_streams"]:
            stream,seed,count=spec["id"],spec["seed"],spec["count"]
            ids=read(folder/(stream+"-ids.json"))
            assert ids["ids"]==[f"{tag}:{stream}:{seed}:{i:06}" for i in range(count)]
            assert ids["model_visible_fields"]==["position","time"]
            noise,y,component=pop.draw(dist,stream,seed,range(count))
            expected=dict(target=y,component=component)
            if not stream.startswith("reference-"):
                expected.update(noise=noise)
            if stream.startswith("sample-"):
                expected.update(bridge_start=.02*y+.98*noise)
            for name,arr in expected.items():
                original=np.load(folder/f"{stream}-{name}.npy",allow_pickle=False)
                assert arr.dtype==original.dtype and arr.shape==original.shape and arr.tobytes()==original.tobytes()
                arrays+=1
            run.event("counter_stream",dataset=tag,stream=stream,count=count)
        for seed in (101,202,303):
            for u in (0,1,2,3999):
                indices=[64*u+i for i in range(64)]
                x,y,_=pop.draw(dist,"training-witness",seed,indices)
                assert np.array_equal(x,pop.draw(dist,"training-witness",seed,indices)[0])
                cost=((x[:,None,:]-y[None,:,:])**2).sum(axis=-1)
                rows,perm=linear_sum_assignment(cost,maximize=False)
                assert np.array_equal(rows,np.arange(64)) and sorted(perm.tolist())==list(range(64))
                assert cost[rows,perm].sum()<=cost.trace()
                sources.append(dict(dataset=tag,seed=seed,update=u,ids=indices,assignment=perm.tolist(),
                    original_sha256=sha256(x.tobytes()+y.tobytes()).hexdigest(),
                    paired_sha256=sha256(x.tobytes()+y[perm].tobytes()).hexdigest(),
                    cost_sha256=sha256(cost.tobytes()).hexdigest(),cost=float(cost[rows,perm].sum())))
                run.event("global_batch",dataset=tag,seed=seed,update=u)
    assert arrays==42
    save(run.path/"assignments.json",sources)
    pairs=[]
    for s in (101,202,303):
        for stage in (1,2):
            for epoch in (0,1,124 if stage==1 else 62):
                order=sorted(range(2048),key=lambda i:(key_hash(f"Lab111/Bpairs/v1|{s}|{stage}|{epoch}|{i}"),i))
                assert set(order)==set(range(2048)) and set(order).isdisjoint(range(2048,2560))
                pairs.append(dict(seed=s,stage=stage,epoch=epoch,order=order))
    save(run.path/"pool-indices.json",pairs)
    img=OTHER/"results/materials-first-v1"
    rows=[json.loads(line) for line in (img/"train.jsonl").read_bytes().splitlines()]
    pix=np.load(img/"train.npy",allow_pickle=False)
    assert len({r["id"] for r in rows})==len(rows)==len(pix)==288
    assert all(r["row"]==i and r["split"]=="train" and r["pixel_sha256"]==sha256(pix[i].tobytes()).hexdigest()
               for i,r in enumerate(rows))
    orders=[]
    for seed in (101,202,303):
        for ep in (0,1,333):
            ids=sorted((r["id"] for r in rows),key=lambda k:(key_hash(f"Lab111/Bimage/v1|shuffle|{seed}|{ep}|{k}"),k))
            batches=[ids[i:i+24] for i in range(0,288,24)]
            assert len(batches)==12 and all(len(batch)==24 for batch in batches)
            orders.append(dict(seed=seed,epoch=ep,batches=batches))
    save(run.path/"image-order.json",orders)
    denominators=[]
    for batch,n in ((64,53),(24,17)):
        x=torch.arange(1,batch+1,dtype=torch.float32)
        valid=x<=n
        weight=torch.where(x.long()%2==1,1.,4.)
        def grad(dummy,den):
            scalar=torch.tensor(0.,requires_grad=True)
            loss=(torch.where(valid,x,dummy)-scalar).square()*weight
            (loss[valid].sum()/den).backward()
            return scalar.grad.item()
        correct=grad(10.,n)
        assert correct==grad(-100.,n) and math.isclose(correct,float(-2*(x[:n]*weight[:n]).sum()/n),rel_tol=2e-6)
        assert not math.isclose(correct,grad(10.,batch)) and not math.isclose(correct,grad(10.,weight[:n].sum()))
        denominators.append(dict(total=batch,valid=n,gradient=correct,wrong_full=grad(10.,batch),
                                 wrong_weight_sum=grad(10.,weight[:n].sum())))
    run.result.update(arrays=arrays,global_assignment_batches=len(sources),teacher_permutations=len(pairs),
                      teacher_content_checked=False,teacher_scope="index namespace and dev split only, no learned teacher",
                      image_epochs_checked=len(orders),denominators=denominators,boundaries=time_checks())
    run.event("input_contract_verified")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--shared-wheels",type=Path,required=True)
    parser.add_argument("--wheels",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    opts=parser.parse_args()
    info=identity(opts.shared_wheels,opts.wheels)
    jobs={r["id"]:r for r in read(LAB/"d-plan-v1.json")["jobs"]}
    for name,slug,fn in ((ENV,"environment",environment_gate),(INPUTS,"inputs",inputs_gate)):
        deps={k:committed(opts.out/"environment",k) for k in jobs[name]["dependencies"]}
        with Attempt(opts.out/slug,jobs[name],dict(cpu=info,dependencies=deps),32*2**20) as run:
            fn(run)
        committed(opts.out/slug,name)


if __name__=="__main__":
    main()
