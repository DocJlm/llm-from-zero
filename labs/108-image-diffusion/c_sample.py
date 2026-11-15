"""Sample four registered C02 slots on CPU, saving raw states and restartable checkpoints."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory, gettempdir
import time

from c_preflight import CIFAR_SHA, CONFIG, INCEPTION_SHA, LAB, WEIGHTS_SHA, digest, load_unet, read, runtime, setup

import numpy as np
from PIL import Image
import psutil
import torch
from diffusers import DDIMPipeline, DDIMScheduler, DDPMPipeline, DDPMScheduler
from filelock import FileLock


def sha(data):
    return hashlib.sha256(data).hexdigest()


def atomic(path, save):
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        staging=Path(tmp.name)
        try:
            save(tmp)
        except BaseException:
            tmp.close()
            staging.unlink(missing_ok=True)
            raise
    staging.replace(path)


def save_json(path, value):
    data=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode()
    atomic(path,lambda f:f.write(data))


def make_pipe(unet, config, route, n):
    if route=="ddpm1000":
        scheduler=DDPMScheduler.from_config(config,timestep_spacing="leading")
        pipe=DDPMPipeline(unet,scheduler)
    else:
        scheduler=DDIMScheduler.from_config(config,timestep_spacing="trailing",set_alpha_to_one=True)
        pipe=DDIMPipeline(unet,scheduler)
    # DDIMPipeline creates its own scheduler from the supplied configuration.
    scheduler=pipe.scheduler
    scheduler.set_timesteps(n)
    times=scheduler.timesteps.tolist()
    assert times==list(range(999,-1,-1000//n))
    assert scheduler.config.prediction_type=="epsilon" and scheduler.config.clip_sample
    assert not scheduler.config.thresholding and not scheduler.config.rescale_betas_zero_snr
    if route=="ddpm1000":assert scheduler.config.variance_type=="fixed_large"
    pipe.set_progress_bar_config(disable=True)
    return pipe,times


def display(x):
    return np.rint(np.clip(x[0]/2+.5,0,1).transpose(1,2,0)*255).astype(np.uint8)


def run_slot(pipe,times,j,slot,folder,binding,deadline,step_limit,check_disk):
    dest=folder/f"slot-{slot:02d}"
    pending=folder/f"slot-{slot:02d}.partial.npz"
    if dest.exists():
        report=read(dest/"report.json")
        if report["binding"]!=binding or report["slot"]!=slot:raise ValueError("Existing slot mismatch")
        if any(digest(dest/name)!=checksum for name,checksum in report["files"].items()):
            raise ValueError("Existing slot files changed")
        pending.unlink(missing_ok=True)
        return True
    generator=torch.Generator(device="cpu").manual_seed(108000000+j["sampling_seed"]*1000000+slot)
    x=torch.randn((1,3,32,32),generator=generator,dtype=torch.float32)
    initial=sha(x.numpy().tobytes())
    snapshots={"initial":x.numpy().copy()}
    trace=[]
    if pending.exists():
        with np.load(pending,allow_pickle=False) as saved:
            assert str(saved["binding"])==binding and int(saved["slot"])==slot
            trace=json.loads(saved["trace"].tobytes())
            assert [r["t"] for r in trace]==times[:len(trace)]
            snapshots={k:saved[k] for k in saved.files if k.startswith(("state_","clean_","initial"))}
            x=torch.from_numpy(saved["current"])
            generator.set_state(torch.from_numpy(saved["rng"]))
            assert sha(snapshots["initial"].tobytes())==initial
            if trace:assert sha(x.numpy().tobytes())==trace[-1]["state_sha256"]
    for index in range(len(trace),len(times)):
        t=times[index]
        eps=pipe.unet(x,t).sample
        kwargs={"generator":generator}
        if j["sampler"]!="ddpm1000":kwargs.update(eta=0.,use_clipped_model_output=False)
        step=pipe.scheduler.step(eps,t,x,**kwargs)
        if t in {999,799,599,399,199,times[-1]}:
            snapshots[f"state_{t}"]=x.numpy().copy()
            snapshots[f"clean_{t}"]=step.pred_original_sample.numpy().copy()
        x=step.prev_sample
        if not torch.isfinite(x).all():raise FloatingPointError(f"Non-finite slot {slot} t={t}")
        trace.append(dict(t=t,target=times[index+1] if index+1<len(times) else -1,
                          state_sha256=sha(x.numpy().tobytes()),eps_rms=float(eps.square().mean().sqrt())))
        stop=time.monotonic()>=deadline or (step_limit is not None and index+1>=step_limit)
        if (stop or (index+1)%100==0) and index+1<len(times):
            atomic(pending,lambda f:np.savez_compressed(f,binding=binding,slot=slot,current=x.numpy(),
                        rng=generator.get_state().numpy(),trace=np.frombuffer(json.dumps(trace).encode(),dtype=np.uint8),**snapshots))
            check_disk()
            if stop:return False
    raw=x.numpy()
    with TemporaryDirectory(dir=folder) as tmp:
        staged=Path(tmp)/"ready"
        staged.mkdir()
        np.savez_compressed(staged/"states.npz",final=raw,final_rng=generator.get_state().numpy(),**snapshots)
        rgb=display(raw)
        Image.fromarray(rgb).save(staged/"image.png")
        save_json(staged/"trace.json",trace)
        names=["states.npz","image.png","trace.json"]
        save_json(staged/"report.json",dict(binding=binding,slot=slot,seed=generator.initial_seed(),initial_sha256=initial,
                 raw_sha256=sha(raw.tobytes()),pixel_sha256=sha(rgb.tobytes()),outside_display=int(((raw < -1)|(raw>1)).sum()),
                 pixels=int(raw.size),model_calls=len(trace),files={f:digest(staged/f) for f in names}))
        staged.rename(dest)
    pending.unlink(missing_ok=True)
    print(j["id"],"slot",slot,"complete",flush=True)
    check_disk()
    return True


def sample(a):
    gate=read(a.gate/"report.json")
    setup()
    env=runtime()
    env["build"]=list(env["build"])
    if not (gate["job"]=="C01-assets" and gate["environment"]==env and gate["weight_sha256"]==WEIGHTS_SHA
            and gate["dataset"]["sha256"]==CIFAR_SHA and gate["feature"]["sha256"]==INCEPTION_SHA):
        raise ValueError("C01 receipt or environment mismatch")
    job=next(j for j in read(LAB/"c-plan-v1.json")["jobs"] if j["id"]==a.job)
    model=a.assets/"model"
    if not a.resume:a.out.mkdir(exist_ok=False)
    if not a.out.is_dir():raise ValueError("Missing output to resume")
    start=time.monotonic()
    unet,_=load_unet(model)
    pipe,times=make_pipe(unet,read(model/"scheduler_config.json"),job["sampler"],job["nfe_per_sample"])
    scheduler_config=dict(pipe.scheduler.config)
    if "_use_default_values" in scheduler_config:
        scheduler_config["_use_default_values"]=sorted(scheduler_config["_use_default_values"])
    spec=dict(job=job["id"],gate=digest(a.gate/"report.json"),weights=WEIGHTS_SHA,configs=CONFIG,
              script=digest(Path(__file__)),loader=digest(LAB/"c_preflight.py"),plan=digest(LAB/"c-plan-v1.json"),
              times=times,targets=times[1:]+[-1],scheduler_config=scheduler_config,samples=job["sample_count"])
    binding=sha(json.dumps(spec,sort_keys=True).encode())
    if a.resume:
        if read(a.out/"plan.json")!=spec:raise ValueError("Run identity differs")
    else:save_json(a.out/"plan.json",spec)
    def disk():
        used=sum(f.stat().st_size for f in a.out.rglob("*") if f.is_file())
        if used>a.disk_mib*1024**2 or shutil.disk_usage(a.out).free<1024**2:raise OSError("Output disk budget reached")
    disk()
    status="completed"
    previous=read(a.out/"report.json") if (a.out/"report.json").is_file() else {}
    try:
        with torch.inference_mode():
            for slot in range(job["sample_count"]):
                if not run_slot(pipe,times,job,slot,a.out,binding,start+a.wall_seconds,a.stop_at_step,disk):
                    status="interrupted"
                    break
    except Exception as exc:
        save_json(a.out/"failure.json",dict(status="failed",job=a.job,slot=slot,binding=binding,
                  exception=type(exc).__name__,message=str(exc),seconds=time.monotonic()-start))
        raise
    reports=[read(p) for p in sorted(a.out.glob("slot-*/report.json"))]
    if previous.get("status")=="completed" and previous.get("slots")==reports:
        return 0
    elapsed=time.monotonic()-start
    save_json(a.out/"report.json",dict(status=status,job=a.job,binding=binding,slots=reports,finished=len(reports),
              elapsed_this_invocation=elapsed,total_seconds=elapsed+previous.get("total_seconds",0),
              wall_seconds=a.wall_seconds,disk_budget_mib=a.disk_mib,
              peak_process_bytes=getattr(psutil.Process().memory_info(),"peak_wset",None)))
    return 0 if status=="completed" else 2


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job",choices=["C02-ddpm1000","C02-ddim100","C02-ddim50"],required=True)
    for flag in ("assets","gate","out"):parser.add_argument("--"+flag,type=Path,required=True)
    parser.add_argument("--wall-seconds",type=float,default=3600)
    parser.add_argument("--disk-mib",type=int,default=64)
    parser.add_argument("--resume",action="store_true")
    parser.add_argument("--stop-at-step",type=int,help="Save and exit at this completed step within the next unfinished slot")
    a=parser.parse_args()
    if min(a.wall_seconds,a.disk_mib)<=0 or (a.stop_at_step is not None and a.stop_at_step<1):parser.error("Use positive budgets")
    lock=Path(gettempdir())/("llm0-c02-"+sha(os.path.normcase(str(a.out.resolve())).encode())+".lock")
    with FileLock(str(lock),timeout=0):sys.exit(sample(a))
