"""Pinned Lab112 CPU training. Keep the original v1 model and optimizer functions unchanged."""
from datetime import datetime, timezone
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sys
import time
import traceback

BOOT=time.perf_counter()
import numpy as np
import torch
import b_flow_experiment_v1 as flow

LAB=Path(__file__).resolve().parent
ROOT=LAB.parents[1]
sys.path.append(str(ROOT/"labs/110-diffusion-transformer"))
import d_cpu_environment as cpu
ARCHS=("independent","coupled")
SEEDS=(11,29,47)
save=flow.write_json
sha=flow.digest


def read(p):
    return json.loads(p.read_bytes())


def now():
    return datetime.now(timezone.utc).isoformat()


def resource(path):
    state=cpu.memory()
    state["free_disk"]=shutil.disk_usage(path).free
    if state["free_disk"]<5*2**30 or state["available_system_bytes"]<1024**3:
        raise OSError("Disk or memory reserve reached")
    return state


def bind(pilot):
    if not __debug__:
        raise RuntimeError("Run without -O")
    run=read(pilot/"report.json")
    cfg,data,rows=flow.setup()
    assert run["status"]=="completed" and run["source_sha256"]==sha(LAB/"b_cpu_preflight.py")
    assert run["protocol"]==flow.protocol_identity(cfg) and run["config"]==cpu.configure()
    assert run["protocol"]["dataset_sha256"]=="66f163d446726dda044903e12d61cea4da68f770c05a6252c9f1ea1a9101e1bd"
    assert run["protocol"]["source_sha256"]=="072ba4b3612f00fa15c1b260b4eb64f7eabdce43cc760e88c2e893bdbca3699b"
    assert run["protocol"]["config_sha256"]=="9c29b8e6e680fafc4f5fa53eee178b6490a09558397cf03714d31663b87eaac7"
    env=run["environment"]
    assert env["python"]==sys.version.split()[0] and env["base_executable_sha256"]==sha(sys._base_executable)
    assert env["packages"]["numpy"]["version"]==np.__version__ and env["packages"]["torch"]["version"]==str(torch.__version__)
    assert torch.get_num_threads()==torch.get_num_interop_threads()==1
    assert all(os.environ.get(k)=="1" for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"))
    assert cfg["train_seeds"]==list(SEEDS) and cfg["micro_batch_cpu"]==2 and cfg["global_batch"]==8
    assert cfg["updates"]==2000 and cfg["checkpoint_every"]==200
    assert cfg["evaluation_seeds"]==[101,103,107,109] and cfg["sample_steps"]==32
    for row in rows:
        flow.pixel_clip(row,data)
    identity=dict(pilot_sha256=sha(pilot/"report.json"),protocol=run["protocol"],micro_batch=2,global_batch=8,
                  driver_sha256=sha(Path(__file__)),runtime=env,controls=run["config"],
                  data_config_sha256=sha(LAB/"b-data-inputs-v2.json"),design_sha256=sha(LAB/"B_EXPERIMENT_DESIGN_V1.md"))
    return cfg,data,rows,identity


def verify_state(path,cfg,identity,arch,seed,step):
    tag=read(path.with_suffix(".json"))
    if tag["identity"]!=identity or (tag["architecture"],tag["seed"],tag["step"])!=(arch,seed,step):
        raise ValueError("Run settings or update mismatch")
    if path.name!=f"step-{step:06}.pt" or tag["sha256"]!=sha(path):
        raise ValueError("Unexpected checkpoint filename or bytes")
    state=flow.read_state(path,cfg)
    if (state["step"],state["architecture"],state["seed"],state["torch_version"],state["device"])!=(
            step,arch,seed,str(torch.__version__),"cpu"):
        raise ValueError("Unexpected payload identity")
    opt=state["optimizer"]
    assert len(opt["state"])==len(state["model"]) and len(opt["param_groups"])==1
    assert all(v.isfinite().all() for v in state["model"].values())
    for item in opt["state"].values():
        assert item["step"].item()==step and item["exp_avg"].isfinite().all() and item["exp_avg_sq"].isfinite().all()
    return state


def train(out,pilot,arch,seed,until,parent):
    out.mkdir(exist_ok=False,parents=True)
    report=dict(architecture=arch,seed=seed,started=now(),status="running",updates=0,
                checkpoints=[],target_step=until,parent=None,imports_and_args_seconds=time.perf_counter()-BOOT)
    try:
        cfg,data,rows,identity=bind(pilot)
        assert 1<=until<=cfg["updates"] and seed in SEEDS and arch in ARCHS
        report.update(identity=identity,resources_before=resource(out))
        if parent:
            first=read(parent.with_suffix(".json"))["step"]
            if not 0<first<until:
                raise ValueError("No remaining steps")
            state=verify_state(parent,cfg,identity,arch,seed,first)
            model,opt,rng=flow.restore(state,cfg,"cpu")
            report["parent"]=dict(file=parent.name,step=first,sha256=sha(parent))
        else:
            first=0
            model=flow.make_model(cfg,arch,seed)
            opt=flow.optimizer_for(model,cfg)
            rng=torch.Generator().manual_seed(200000+seed)
        report["parameters"]=sum(p.numel() for p in model.parameters())
        assert report["parameters"]=={"independent":45488,"coupled":45872}[arch]
        tick=time.perf_counter()
        with (out/"steps.jsonl").open("x",encoding="utf8",newline="\n") as log:
            for u in range(first,until):
                t=time.perf_counter()
                current=flow.train_rows(rows,u,seed,cfg)
                assert len(current)==8 and all(row["split"]=="train" for row in current)
                result=flow.update(model,opt,current,data,cfg,rng,2,"cpu")
                duration=time.perf_counter()-t
                assert math.isfinite(result["loss"]) and math.isfinite(result["pre_clip_grad_norm"])
                report["updates"]+=1
                entry=dict(step=u+1,sample_ids=[r["id"] for r in current],seconds=duration,**result)
                log.write(json.dumps(entry,allow_nan=False)+"\n")
                log.flush()
                if (u+1)%200==0 or u+1==until:
                    p=out/f"step-{u+1:06}.pt"
                    record=flow.save_state(p,model,opt,rng,u+1,seed,arch,cfg)
                    record.update(architecture=arch,seed=seed,identity=identity)
                    save(p.with_suffix(".json"),record)
                    verify_state(p,cfg,identity,arch,seed,u+1)
                    report["checkpoints"].append(dict(file=p.name,sha256=sha(p),step=u+1,metadata=sha(p.with_suffix(".json")),
                                                       elapsed=time.perf_counter()-tick,resources=resource(out)))
                    print(arch,seed,u+1,result["loss"],flush=True)
        report.update(status="completed",training_seconds=time.perf_counter()-tick,steps_sha256=sha(out/"steps.jsonl"),
                      videos=report["updates"]*8,future_frames=report["updates"]*64,resources_after=resource(out))
    except Exception:
        report.update(status="failed",traceback=traceback.format_exc())
        raise
    finally:
        report.update(ended=now(),elapsed=time.perf_counter()-BOOT)
        save(out/"report.json",report)
    save(out/"COMMITTED.json",dict(report=sha(out/"report.json"),step=until,seed=seed,architecture=arch))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--pilot",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--architecture",choices=ARCHS,required=True)
    parser.add_argument("--seed",choices=SEEDS,type=int,required=True)
    parser.add_argument("--until",type=int,required=True)
    parser.add_argument("--resume",type=Path)
    args=parser.parse_args()
    train(args.out,args.pilot,args.architecture,args.seed,args.until,args.resume)
