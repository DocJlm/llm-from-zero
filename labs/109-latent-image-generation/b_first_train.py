"""Train a registered Lab109 first-stage CPU job, saving only complete update boundaries."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import sys
import time

import numpy as np
import torch

from b_gate import LAB, digest, read, tensor_sha
from b_models import FirstStage, construct, seeded

MATERIAL = LAB / "results/materials-first-v1"
ROUTES = ("AE", "KL", "VQ")


def named_digest(pairs):
    checksum = hashlib.sha256()
    for name, tensor in pairs:
        checksum.update(json.dumps([name, list(tensor.shape), str(tensor.dtype), tensor_sha(tensor)]).encode())
    return checksum.hexdigest()


def save_json(path, value):
    data = (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()
    partial = path.with_suffix(".tmp")
    partial.write_bytes(data)
    partial.replace(path)


def peak_memory():
    if os.name != "nt":
        import resource
        value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return int(value if sys.platform == "darwin" else value * 1024)
    from ctypes import wintypes
    class Memory(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD),
                    ("peak", ctypes.c_size_t), ("other", ctypes.c_size_t * 7)]
    counters = Memory()
    counters.cb = ctypes.sizeof(counters)
    handle = ctypes.c_void_p(-1)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
        raise ctypes.WinError()
    return int(counters.peak)


def job_table():
    return {j["id"]: j for j in read(LAB/"b-plan-v1.json")["jobs"]}


def setup(seed):
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(seed)
    np.random.seed(seed)
    random.seed(seed)


def binding(route, gates):
    receipt = gates / ("G-"+route) / "report.json"
    gate = read(receipt)
    if not (gate["job"] == "G-"+route and gate["passed"] and gate["identical_reload"]):
        raise ValueError("The matching G construction gate has not passed")
    for name, expected in gate["sources"].items():
        if digest(LAB/name) != expected:
            raise ValueError("Construction source or design changed: "+name)
    env = gate["environment"]
    if (env["versions"]["torch"] != str(torch.__version__) or env["versions"]["numpy"] != np.__version__
            or env["python"] != platform.python_version() or env["os"] != platform.platform()
            or env["base_executable_sha256"] != digest(Path(sys._base_executable))):
        raise ValueError("Use the verified CPU environment or rerun G in the new environment")
    material_hash = digest(MATERIAL/"report.json")
    if material_hash != gate["material_report_sha256"]:
        raise ValueError("Material report differs from G")
    artifacts = {Path(a["path"]).name:a["sha256"] for a in read(MATERIAL/"report.json")["artifacts"]}
    materials = {n:digest(MATERIAL/n) for n in ("train.npy","train.jsonl")}
    if any(materials[n] != artifacts[n] for n in materials):
        raise ValueError("Training inputs differ from their registered identities")
    return dict(route=route, sources={**gate["sources"],"b_first_train.py":digest(Path(__file__))},
                material_report_sha256=material_hash, materials=materials, environment=env,
                gate_sha256=digest(receipt), deterministic=True)


class Training:
    def __init__(self, job, gates):
        self.job = job
        self.route = job["route"]
        self.seed = job["seed"]
        self.design = read(LAB/"b-design-v1.json")
        self.spec = self.design["first_stage"]
        self.binding = binding(self.route, gates)
        layout = read(LAB/"b-layout-v1.json")["models"]
        with torch.random.fork_rng(devices=[]):
            self.model = FirstStage(self.route)
        opt = self.design["optimizer"]
        self.adam = torch.optim.Adam(self.model.parameters(), lr=opt["lr"], betas=tuple(opt["betas"]),
                    eps=opt["eps"], weight_decay=opt["weight_decay"], amsgrad=opt["amsgrad"],
                    foreach=opt["foreach"], fused=opt["fused"])
        self.model.load_state_dict(construct(self.route,self.seed,layout).state_dict(),strict=True)
        if self.seed == 101:
            expected = read(gates/("G-"+self.route)/"report.json")["parameter_checks"]
            actual = dict(self.model.named_parameters())
            assert all(tensor_sha(actual[p["name"]]) == p["sha256"] for p in expected)
        self.streams = {name:seeded("stream",self.route,self.seed,name) for name in self.design["random"]["train_names"]}
        train = torch.from_numpy(np.load(MATERIAL/"train.npy",allow_pickle=False))
        self.images = train.permute(0,3,1,2).contiguous().float()/127.5-1
        self.completed = 0
        self.usage = torch.zeros(64,dtype=torch.int64) if self.route == "VQ" else None

    def step(self, detailed):
        self.adam.zero_grad(set_to_none=True)
        b = self.spec["batch"]
        idx = torch.randint(len(self.images),(b,),generator=self.streams["indices"])
        xi = torch.randn((b,*self.spec["latent_shape"]),generator=self.streams["posterior"]) if self.route=="KL" else None
        _, loss, terms, values = self.model(self.images[idx],xi)
        if not torch.isfinite(loss):
            raise FloatingPointError("Non-finite loss")
        loss.backward()
        if detailed:
            gradients = named_digest((n,p.grad) for n,p in self.model.named_parameters())
        norm = torch.nn.utils.clip_grad_norm_(self.model.parameters(),self.design["optimizer"]["gradient_clip_l2"],
                                              error_if_nonfinite=True,foreach=False)
        self.adam.step()
        self.completed += 1
        row = dict(step=self.completed, indices=tensor_sha(idx), posterior=tensor_sha(xi) if xi is not None else None,
                   loss=float(loss.detach()), preclip_norm=float(norm), terms={n:float(t.detach()) for n,t in terms.items()})
        if self.usage is not None:
            counts = torch.bincount(values["indices"].detach().flatten(), minlength=64)
            self.usage += counts
            row["code_counts"] = counts.tolist()
        if detailed:
            moments = ((name+"."+key,value) for name,p in self.model.named_parameters()
                       for key,value in sorted(self.adam.state[p].items()))
            row.update(gradients=gradients, raw=named_digest(self.model.named_parameters()),
                       adam=named_digest(moments),streams={n:tensor_sha(g.get_state()) for n,g in self.streams.items()})
        return row

    @torch.inference_mode()
    def probe(self):
        x = self.images[[0,215]]
        xi = torch.zeros((2,*self.spec["latent_shape"])) if self.route=="KL" else None
        prediction,_,_,_ = self.model(x,xi)
        return prediction.detach().numpy().copy()

    def save(self,out):
        engine,keys,pos,gauss,cached = np.random.get_state()
        state = dict(schema=1,job=self.job["id"],seed=self.seed,binding=self.binding,completed=self.completed,
                     raw=self.model.state_dict(),adam=self.adam.state_dict(),streams={n:g.get_state() for n,g in self.streams.items()},
                     python_rng=random.getstate(),numpy_rng=(engine,keys.tolist(),pos,gauss,cached),
                     torch_rng=torch.get_rng_state(),cuda_rng=[],vq_usage=self.usage)
        path = out/f"step-{self.completed:04d}.pt"
        temp = path.with_suffix(".partial")
        with temp.open("xb") as stream:
            torch.save(state,stream)
        temp.replace(path)
        return path

    def restore(self,path):
        parent = read(path.parent/"report.json")
        if parent["checkpoints"].get(path.name) != digest(path):
            raise ValueError("Checkpoint does not match its recorded SHA")
        state = torch.load(path,map_location="cpu",weights_only=True)
        if (state["schema"],state["job"],state["seed"],state["binding"]) != (1,self.job["id"],self.seed,self.binding):
            raise ValueError("Checkpoint job, materials, environment or implementation changed")
        self.model.load_state_dict(state["raw"],strict=True)
        self.adam.load_state_dict(state["adam"])
        self.completed = state["completed"]
        self.usage = state["vq_usage"]
        if self.route == "VQ":
            assert self.usage.shape==(64,) and self.usage.dtype==torch.int64 and int(self.usage.sum())==self.completed*24*64
        else:
            assert self.usage is None
        if self.streams.keys()!=state["streams"].keys() or state["cuda_rng"]:
            raise ValueError("Unexpected RNG inventory")
        for n,g in self.streams.items():
            g.set_state(state["streams"][n])
        random.setstate(state["python_rng"])
        engine,keys,pos,gauss,cached = state["numpy_rng"]
        np.random.set_state((engine,np.array(keys,dtype=np.uint32),pos,gauss,cached))
        torch.set_rng_state(state["torch_rng"])


def train(args,job):
    setup(job["seed"])
    run = Training(job,args.gates)
    diagnostic = job["group"]=="R"
    budget = job["continuous"] if diagnostic else job["optimizer_updates"]
    if not diagnostic:
        if args.recovery is None:raise ValueError("Provide the corresponding R receipt")
        gate = read(args.recovery/("R-"+run.route)/"report.json")
        if not (gate["passed"] and gate["matched_steps"]==20 and gate["binding"]==run.binding):
            raise ValueError("Incompatible recovery gate")
    if args.resume:
        run.restore(args.resume)
    start = run.completed
    target = budget if args.stop_at is None else args.stop_at
    if not start<target<=budget:raise ValueError("Target must be later than the checkpoint and within the registered budget")
    out=args.out
    out.mkdir(parents=True,exist_ok=False)
    save_json(out/"plan.json",dict(job=job,binding=run.binding,start=start,target=target,wall_seconds=args.wall_seconds))
    print(f'{job["id"]}: {start} -> {target} of {budget} updates; batch {run.spec["batch"]}',flush=True)
    begin=time.monotonic()
    marks=set(run.spec["checkpoints"]) if not diagnostic else set()
    saved={}
    def report(status):
        save_json(out/"report.json",dict(job=job["id"],binding=run.binding,seed=run.seed,started_at_step=start,
                  completed=run.completed,budget=budget,status=status,
                  trace_sha256=digest(out/"trace.jsonl") if (out/"trace.jsonl").exists() else None,
                  checkpoints=dict(saved),parent_checkpoint_sha256=digest(args.resume) if args.resume else None,
                  vq_usage=run.usage.tolist() if run.usage is not None else None,seconds=time.monotonic()-begin,
                  peak_process_bytes=peak_memory(),gpu_peak_bytes=None))
    def snapshot():
        p=run.save(out)
        saved[p.name]=digest(p)
        np.save(out/f"probe-{run.completed:04d}.npy",run.probe(),allow_pickle=False)
        report("running")
    try:
        if start==0:snapshot()
        with (out/"trace.jsonl").open("x",encoding="utf8",newline="\n") as log:
            while run.completed<target:
                row=run.step(diagnostic)
                log.write(json.dumps(row,allow_nan=False)+"\n")
                timed_out=time.monotonic()-begin>=args.wall_seconds
                if timed_out or run.completed in marks or run.completed==target:
                    log.flush()
                    snapshot()
                if timed_out:break
    except Exception as exc:
        save_json(out/"failure.json",dict(job=job["id"],last_completed=run.completed,error=str(exc),type=type(exc).__name__))
        raise
    report("complete" if run.completed==budget else "interrupted")


if __name__=="__main__":
    jobs=job_table()
    parser=argparse.ArgumentParser(description=__doc__)
    permitted = [name for name, spec in jobs.items()
                 if spec["group"] == "AT" or (spec["group"] == "R" and name == "R-" + spec["route"])]
    parser.add_argument("--job",required=True,choices=permitted)
    for flag in ("gates","out"):parser.add_argument("--"+flag,type=Path,required=True)
    parser.add_argument("--recovery",type=Path)
    parser.add_argument("--resume",type=Path)
    parser.add_argument("--stop-at",type=int)
    parser.add_argument("--wall-seconds",type=float,default=3600)
    a=parser.parse_args()
    if not a.wall_seconds>0:parser.error("Positive wall limit required")
    train(a,jobs[a.job])
