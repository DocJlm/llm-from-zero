"""Run the CPU B00 construction, B06 diagnostic trajectory, or an explicit full B01 training job."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import time

import numpy as np
import torch
from torch.nn import functional as F

from b_network import initialize

LAB = Path(__file__).resolve().parent
MATERIAL = LAB / "results/b-materials-first-v1"


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    with path.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def tensor_hash(tensor):
    return sha(tensor.detach().contiguous().numpy().tobytes())


def named_hash(pairs):
    digest = hashlib.sha256()
    for name, value in pairs:
        digest.update(json.dumps([name, list(value.shape), str(value.dtype), tensor_hash(value)]).encode())
    return digest.hexdigest()


def job_table():
    return {j["id"]: j for j in read(LAB/"b-plan-v1.json")["jobs"]}


def setup(seed):
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(seed)
    random.seed(seed)
    np.random.seed(seed)


def binding(task):
    receipt = read(MATERIAL/"report.json")
    if not receipt["passed"]:
        raise ValueError("Material preparation failed")
    files = {row["name"]:row["sha256"] for row in receipt["files"]}
    names = ["b-design-v1.json", "b-plan-v1.json", "schedule.json", "parameter-layouts.json", task.lower()+"-train.npy"]
    identities = {n:file_hash(MATERIAL/n) for n in names}
    for n in names:
        if identities[n] != files[n]:
            raise ValueError("Frozen material differs: " + n)
    for n in ("b-design-v1.json","b-plan-v1.json"):
        if file_hash(LAB/n) != identities[n]:
            raise ValueError("Specification differs: " + n)
    return dict(task=task, materials=identities, sources={n:file_hash(LAB/n) for n in ("b_materials.py","b_network.py","b_train.py")},
                torch=str(torch.__version__), numpy=np.__version__, python=platform.python_version(),
                device="cpu", dtype="float32", deterministic=True, threads=1)


class Training:
    def __init__(self, job):
        self.job = job
        self.task = job["task"]
        self.design = read(LAB/"b-design-v1.json")
        self.spec = self.design[self.task]
        self.seed = job.get("training_seed",101)
        setup(self.seed)
        base = 1000000*int(self.task[1:])+self.seed
        self.streams = {key:torch.Generator().manual_seed(base+offset) for key,offset in
                        (("init",0),("data",10000),("time",20000),("noise",30000))}
        self.identity = binding(self.task)
        self.data = torch.from_numpy(np.load(MATERIAL/(self.task.lower()+"-train.npy"),allow_pickle=False)).float()
        self.abar = torch.tensor(read(MATERIAL/"schedule.json")["abar_including_clean"][1:],dtype=torch.float32)
        self.model = initialize(self.task,self.streams["init"])
        self.ema = copy.deepcopy(self.model).requires_grad_(False).eval()
        opt = self.design["optimizer"]
        self.optimizer = torch.optim.Adam(self.model.parameters(),lr=self.spec["lr"],betas=tuple(opt["betas"]),eps=opt["eps"],
                                          weight_decay=opt["weight_decay"],amsgrad=opt["amsgrad"],foreach=opt["foreach"],fused=opt["fused"])
        self.completed = 0

    def noisy(self, clean, k, eps):
        a = self.abar[k].reshape((-1,)+(1,)*(clean.ndim-1))
        return a.sqrt()*clean+(1-a).sqrt()*eps

    def probe(self):
        clean = self.data[[0,-1]]
        k = torch.tensor([0,255])
        eps = torch.linspace(-1,1,clean.numel()).reshape_as(clean)
        return self.noisy(clean,k,eps),k,eps

    def step(self, details=False):
        batch = self.spec["batch"]
        idx = torch.randint(len(self.data),(batch,),generator=self.streams["data"])
        k = torch.randint(256,(batch,),generator=self.streams["time"])
        clean = self.data[idx]
        eps = torch.randn(clean.shape,generator=self.streams["noise"])
        self.optimizer.zero_grad(set_to_none=True)
        predicted = self.model(self.noisy(clean,k,eps),k)
        loss = F.mse_loss(predicted,eps)
        if not torch.isfinite(loss):
            raise FloatingPointError("Nonfinite loss")
        loss.backward()
        if details:
            gradients = named_hash((name,p.grad) for name,p in self.model.named_parameters())
        norm = torch.nn.utils.clip_grad_norm_(self.model.parameters(),self.design["optimizer"]["grad_clip"],error_if_nonfinite=True)
        self.optimizer.step()
        decay = self.design["ema_decay"]
        with torch.no_grad():
            for avg,raw in zip(self.ema.parameters(), self.model.parameters(), strict=True):
                avg.mul_(decay).add_(raw,alpha=1-decay)
        self.completed += 1
        row = dict(step=self.completed, loss=float(loss.detach()), pre_clip_norm=float(norm),
                   index_sha256=tensor_hash(idx), time_sha256=tensor_hash(k), noise_sha256=tensor_hash(eps))
        if details:
            moments = ((name+"."+key,value) for name,p in self.model.named_parameters()
                       for key,value in sorted(self.optimizer.state[p].items()))
            row.update(gradient_sha256=gradients, raw_sha256=named_hash(self.model.named_parameters()),
                       ema_sha256=named_hash(self.ema.named_parameters()), adam_sha256=named_hash(moments))
        return row

    def snapshot(self):
        engine,keys,cursor,gauss,cached = np.random.get_state()
        return dict(schema=1,job=self.job["id"],binding=self.identity,seed=self.seed,completed=self.completed,
                    raw=self.model.state_dict(),ema=self.ema.state_dict(),adam=self.optimizer.state_dict(),
                    streams={k:g.get_state() for k,g in self.streams.items()},python_rng=random.getstate(),
                    numpy_rng=(engine,keys.tolist(),cursor,gauss,cached),torch_rng=torch.get_rng_state(),cuda_rng=[])

    def save(self, folder):
        target=folder/f"step-{self.completed:04d}.pt"
        temp=target.with_suffix(".tmp")
        with temp.open("xb") as stream:
            torch.save(self.snapshot(),stream)
        os.replace(temp,target)
        return target

    def restore(self, path):
        state=torch.load(path,map_location="cpu",weights_only=True)
        if state["schema"]!=1 or state["binding"]!=self.identity or state["job"]!=self.job["id"] or state["seed"]!=self.seed:
            raise ValueError("Checkpoint job, material, implementation or environment differs")
        self.model.load_state_dict(state["raw"],strict=True)
        self.ema.load_state_dict(state["ema"],strict=True)
        self.optimizer.load_state_dict(state["adam"])
        self.completed=state["completed"]
        if not isinstance(self.completed,int) or self.completed<0:
            raise ValueError("Invalid update boundary")
        if set(state["streams"])!=set(self.streams) or state["cuda_rng"]:
            raise ValueError("Incompatible generator inventory")
        for name,g in self.streams.items():
            g.set_state(state["streams"][name])
        random.setstate(state["python_rng"])
        engine,keys,cursor,gauss,cached=state["numpy_rng"]
        np.random.set_state((engine,np.asarray(keys,dtype=np.uint32),cursor,gauss,cached))
        torch.set_rng_state(state["torch_rng"])


def construction(run,out):
    x,k,eps=run.probe()
    prediction=run.model(x,k)
    assert prediction.shape==x.shape and prediction.dtype==torch.float32
    F.mse_loss(prediction,eps).backward()
    parameters=list(run.model.named_parameters())
    layout=read(MATERIAL/"parameter-layouts.json")[run.task]["variables"]
    gradients=[]
    for (name,p),spec in zip(parameters,layout,strict=True):
        assert spec["name"]==name and spec["shape"]==list(p.shape) and p.grad is not None and torch.isfinite(p.grad).all()
        gradients.append(dict(name=name,shape=list(p.shape),norm=float(p.grad.norm()),gradient_sha256=tensor_hash(p.grad)))
    count=sum(p.numel() for _,p in parameters)
    assert count==run.spec["parameters"] and not run.optimizer.state
    checkpoint=run.save(out)
    fresh=Training(run.job)
    fresh.restore(checkpoint)
    with torch.no_grad():
        reloaded=fresh.model(x,k)
        assert torch.equal(prediction,reloaded) and torch.equal(reloaded,fresh.ema(x,k))
    write(out/"report.json",dict(job=run.job["id"],binding=run.identity,passed=True,parameters=count,gradients=gradients,
        shape=list(x.shape),input_k=k.tolist(),output_sha256=tensor_hash(prediction),reload_sha256=tensor_hash(reloaded),
        loss=float(F.mse_loss(reloaded,eps)),checkpoint_sha256=file_hash(checkpoint),optimizer_updates=0))


def train(run,out,target,resume,wall):
    started=time.monotonic()
    budget=run.job.get("optimizer_updates",run.job.get("continuous_updates"))
    if resume:
        run.restore(resume)
    if not run.completed<target<=budget:
        raise ValueError("Target must be a later complete update within the registered budget")
    start_step=run.completed
    marks=set(run.spec["checkpoints"]) if run.job["group"]=="B01" else set()
    saved={}
    def save_boundary():
        p=run.save(out)
        saved[p.name]=file_hash(p)
    if start_step==0:
        save_boundary()
    x,k,eps=run.probe()
    with torch.no_grad():
        baseline=float(F.mse_loss(run.model(x,k),eps))
    with (out/"trace.jsonl").open("x",encoding="utf8",newline="\n") as stream:
        while run.completed<target:
            row=run.step(details=run.job["group"]=="B06")
            stream.write(json.dumps(row,allow_nan=False)+"\n")
            if run.completed in marks or run.completed==target or time.monotonic()-started>=wall:
                stream.flush()
                save_boundary()
                if time.monotonic()-started>=wall:
                    break
    with torch.no_grad():
        raw=run.model(x,k)
        ema=run.ema(x,k)
    write(out/"report.json",dict(job=run.job["id"],binding=run.identity,seed=run.seed,started_at_step=start_step,
          completed=run.completed,budget=budget,status="complete" if run.completed==budget else "interrupted",
          parent_checkpoint_sha256=file_hash(resume) if resume else None,checkpoints=saved,
          initial_probe_loss=baseline,probe_raw_loss=float(F.mse_loss(raw,eps)),probe_ema_loss=float(F.mse_loss(ema,eps)),
          raw_probe_sha256=tensor_hash(raw),ema_probe_sha256=tensor_hash(ema),
          trace_sha256=file_hash(out/"trace.jsonl"),seconds=time.monotonic()-started))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job",required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--checks",type=Path,help="Directory containing each prerequisite's report")
    parser.add_argument("--resume",type=Path)
    parser.add_argument("--stop-at",type=int)
    parser.add_argument("--wall-seconds",type=float,default=3600)
    args=parser.parse_args()
    job=job_table().get(args.job)
    if not job or job["group"] not in {"B00","B01","B06"}:parser.error("Select a registered B00, B01 or B06 job")
    if not args.wall_seconds>0:parser.error("Positive wall budget required")
    if job["group"]=="B00" and (args.stop_at is not None or args.resume):parser.error("B00 has zero optimizer updates")
    run=Training(job)
    for dep in job["depends_on"]:
        if not args.checks:parser.error("Provide the prerequisite result directory with --checks")
        check=read(args.checks/dep/"report.json")
        if check.get("job")!=dep or check.get("passed") is not True or check.get("binding")!=run.identity:
            raise ValueError("Incompatible prerequisite: "+dep)
    args.out.mkdir(parents=True,exist_ok=False)
    write(args.out/"plan.json",dict(job=job,binding=run.identity,stop_at=args.stop_at,wall_seconds=args.wall_seconds))
    try:
        if job["group"]=="B00":
            construction(run,args.out)
        else:
            target=args.stop_at if args.stop_at is not None else job.get("optimizer_updates",job.get("continuous_updates"))
            train(run,args.out,target,args.resume,args.wall_seconds)
    except Exception as exc:
        write(args.out/"failure.json",dict(error=type(exc).__name__,message=str(exc),completed=run.completed))
        raise


if __name__=="__main__":
    main()
