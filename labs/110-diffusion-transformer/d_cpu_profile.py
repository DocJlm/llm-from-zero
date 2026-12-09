"""D05 single-process CPU. One fresh interpreter per repeat; do not parallelize benchmark jobs."""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import time
import traceback

from d_cpu_resume import LAB, JOBS as D03, dependency, host_sample, now, read, rows, save, sha

JOBS={j["id"]:j for j in read(LAB/"d-plan-v1.json")["jobs"] if j["group"]=="D05"
      and j["environment"] in ("B-cpu-full","B-cpu-accum")}


def verify(opts,job):
    pred,=job["depends_on"]
    prior=opts.d03/pred
    manifest=read(prior/"manifest.json")
    for name,record in manifest.items():
        assert sha(prior/name)==record["sha256"]
    profile,initial=dependency(opts,D03[pred])
    audit=read(opts.resume_audit)["jobs"][pred]
    assert profile==read(prior/"identity.json")
    assert job["config"]==D03[pred]["config"] and audit["manifest_sha256"]==sha(prior/"manifest.json")
    assert audit["suffix_equal"]==13 and read(prior/"result.json")["same_state"]
    identity=dict(training=profile,d03_sha256=audit["manifest_sha256"],audit_sha256=sha(opts.resume_audit),
                  job=job,source=sha(Path(__file__)),initial=sha(initial/"initial.json"))
    return identity,rows(prior/"continuous"),read(initial/"initial.json")


def training_step(run,step):
    from d_cpu_compare import backward,update
    start=time.perf_counter_ns()
    info,args,target=run.batch()
    inputs_done=time.perf_counter_ns()
    run.attempts+=1
    run.pending=24//run.micro
    gradients,stats=backward(run.net,args,target,24,run.micro)
    if stats["missing"]:
        raise RuntimeError("Missing gradients")
    _,preclip=update(run.net,run.opt,run.ema,step)
    run.pending=0
    run.completed=step
    run.epoch,run.cursor=divmod(step*24,288)
    done=time.perf_counter_ns()
    assert math.isfinite(preclip) and run.attempts==step
    return dict(step=step,valid=24,updates=run.completed,micro=run.micro,epoch=run.epoch,cursor=run.cursor,
                loss_hex=stats["loss"].hex(),per_sample_hex=[loss.hex() for loss in stats["individual_losses"]],
                preclip_hex=preclip.hex(),batch=info,zero_tensors=stats["zero_tensors"],missing=stats["missing"],
                dtype="float32",optimizer_updated=True,ema_updated=bool(run.ema),scaler=None,
                input_ns=inputs_done-start,transfer_ns=None,training_ns=done-inputs_done)


def validate(run,args,target):
    import torch
    from b_probe import tensor_sha
    report={}
    run.net.eval()
    with torch.no_grad():
        for name in ("raw","ema"):
            if name=="ema" and not run.ema:
                continue
            if name=="raw":
                pred=run.net(*args)
            else:
                from copy import deepcopy
                shadow=deepcopy(run.net).eval()
                shadow.load_state_dict(run.ema,strict=True)
                pred=shadow(*args)
            assert pred.isfinite().all()
            report[name]=dict(mse=(pred-target).square().mean().item(),sha256=tensor_sha(pred))
    run.net.train()
    return report


def trial(opts,folder,job):
    start=time.perf_counter_ns()
    index=opts.trial
    sub=folder/f"repeat-{index}"
    sub.mkdir()
    spawned=int(sys.stdin.buffer.readline())
    if spawned!=os.getppid() and not (spawned==os.getpid() and opts.parent==os.getppid()):
        raise RuntimeError("Unexpected child identity")
    identity,proof,initial=verify(opts,job)
    from d_checkpoint import Training,publish,committed,fingerprint
    if index==1:
        save(folder/"identity.json",identity)
    else:
        assert identity==read(folder/"identity.json")
    binding=sha(folder/"identity.json")
    micro=identity["training"]["environment"]["profile"]["microbatch"]
    points=[]
    def sample(stage):
        points.append(dict(stage=stage,elapsed_ns=time.perf_counter_ns()-start,**host_sample(opts.parent)))
    sample("after_imports_and_dependencies")
    ready=time.perf_counter_ns()
    run=Training(job["model"],micro,binding)
    assert run.initial==initial
    init_done=time.perf_counter_ns()
    sample("initial_model")
    report=dict(pid=os.getpid(),coordinator=opts.parent,spawned_pid=spawned,repeat=index,initial_sha256=fingerprint(initial),
                imports_and_binding_ns=ready-start,model_data_optimizer_init_ns=init_done-ready)
    events=[]
    with (sub/"rank0.jsonl").open("x",encoding="utf8",newline="\n") as stream:
        for label,lo,hi in (("warmup",1,10),("measured",11,60)):
            wall_start=time.perf_counter_ns()
            for step in range(lo,hi+1):
                if shutil.disk_usage(folder).free<2*2**30:
                    raise OSError("Insufficient disk reserve")
                item=training_step(run,step)
                events.append(item)
                stream.write(json.dumps(item,allow_nan=False)+"\n")
                stream.flush()
                sample(f"step-{step}")
                if time.monotonic()>=opts.deadline:
                    publish(sub/"interrupted",run.snapshot())
                    raise TimeoutError("Stopped at an update boundary")
            wall=time.perf_counter_ns()-wall_start
            subset=events[lo-1:hi]
            report[label]=dict(wall_ns=wall,updates=len(subset),presentations=24*len(subset),
                               input_ns=sum(e["input_ns"] for e in subset),transfer_ns=None,
                               training_ns=sum(e["training_ns"] for e in subset),
                               samples_per_second=len(subset)*24*1e9/wall)
    for before,actual in zip(proof,events[:20],strict=True):
        assert before["batch"]==actual["batch"] and before["loss_hex"]==actual["loss_hex"]
        assert before["individual_losses_hex"]==actual["per_sample_hex"] and before["preclip_hex"]==actual["preclip_hex"]
    report["matched_d03_input_and_loss_steps"]=20
    end=run.snapshot()
    report["state_sha256"]=fingerprint(end)
    report["numerics_sha256"]=fingerprint([{k:v for k,v in e.items() if not k.endswith("_ns")} for e in events])
    # Use a throw-away stream state for a forward-only probe, then restore it before serialization.
    from d_checkpoint import restore_random
    start_test=time.perf_counter_ns()
    batch,args,target=run.batch()
    report["probe"]=validate(run,args,target)
    restore_random(end["rng"],run.local)
    report["validation_ns"]=time.perf_counter_ns()-start_test
    sample("validation")
    assert fingerprint(run.snapshot())==report["state_sha256"]
    start_save=time.perf_counter_ns()
    publish(sub/"checkpoint",end)
    report["commit_ns"]=time.perf_counter_ns()-start_save
    sample("commit")
    assert fingerprint(committed(sub/"checkpoint",binding,60))==report["state_sha256"]
    report["elapsed_ns"]=time.perf_counter_ns()-start
    save(sub/"timings.json",report)
    save(sub/"resources.json",dict(samples=points,process_peak_bytes=max(x["process_peak_bytes"] for x in points),
         steady_sample_peak_bytes=max(x["rank0_working_set_bytes"] for x in points if x["stage"].startswith("step-") and int(x["stage"][5:])>=11),
         sampled_combined_peak_bytes=max(x["sampled_sum_bytes"] for x in points),
         min_available_ram_bytes=min(x["available_system_bytes"] for x in points),
         gpu_allocated=None,gpu_reserved=None))


def run(opts):
    started=time.monotonic()
    job=JOBS[opts.job]
    folder=opts.out/job["id"]
    if opts.trial:
        trial(opts,folder,job)
        return
    folder.mkdir(exist_ok=False,parents=True)
    result=dict(job=opts.job,attempt=opts.out.name,status="running",started_at=now())
    cold=[]
    try:
        budget,=[r for r in read(LAB/"d-resources-v1.json")["B_states"] if r["model"]==job["model"]]
        payload=3*budget["checkpoint_tensor_payload_lower_bytes"]+64*2**20
        space_before=shutil.disk_usage(folder).free
        reserve=(5*payload+3)//4+2*2**30
        save(folder/"plan.json",dict(job=job,lower_bounds=budget,payload_estimate=payload,disk_required=reserve,
             disk_before=space_before,limit_seconds=3600,protocol="3 serial fresh processes. 10 warmup then 50 measured updates. "
             "Measured wall includes inputs, training, clock, logging and boundary checks. CPU data already resident, "
             "no device transfer. Fixed diagnostic forward and checkpoint write/readback after the window."))
        if space_before<reserve:
            raise OSError("Insufficient reserved disk space")
        assert job["repetitions"]==3 and job["warmup_updates"]==10 and job["measured_updates"]==50
        trials=[]
        for r in (1,2,3):
            before=time.perf_counter_ns()
            cmd=[sys.executable,"-B","-X","utf8",str(Path(__file__).resolve()),*sys.argv[1:],
                 "--trial",str(r),"--parent",str(os.getpid()),"--deadline",str(started+3600)]
            with subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.PIPE) as child:
                _,err=child.communicate(input=f"{child.pid}\n".encode("ascii"))
                if err:
                    (folder/f"repeat-{r}-stderr.txt").write_bytes(err)
                if child.returncode:
                    raise RuntimeError(err.decode("utf8","replace"))
            cold.append(time.perf_counter_ns()-before)
            trials.append(read(folder/f"repeat-{r}/timings.json"))
        for field in ("initial_sha256","state_sha256","numerics_sha256","probe"):
            assert all(r[field]==trials[0][field] for r in trials)
        speeds=[t["measured"]["samples_per_second"] for t in trials]
        result.update(status="completed",warmup_updates=30,measured_updates=150,actual_updates=180,
                      measured_presentations=3600,total_presentations=4320,all_repeats_identical_numerics=True,
                      throughputs=speeds,median_samples_per_second=statistics.median(speeds))
    except Exception:
        result.update(status="interrupted" if list(folder.glob("*/interrupted/COMMITTED.json")) else "failed",
                      error=traceback.format_exc())
        raise
    finally:
        result.update(ended_at=now(),logged_steps={p.parent.name:len(p.read_bytes().splitlines()) for p in folder.glob("*/rank0.jsonl")})
        save(folder/"result.json",result)
        save(folder/"resources.json",dict(child_lifetimes_ns=cold,seconds=time.monotonic()-started,
             bytes_before_manifest=sum(p.stat().st_size for p in folder.rglob("*") if p.is_file()),
             scope="Worker peak since process launch, sampled window RSS and sampled sum including coordinator and worker launcher. Shared pages may be counted twice."))
        save(folder/"manifest.json",{p.relative_to(folder).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p))
              for p in sorted(folder.rglob("*")) if p.is_file()})
    print(job["id"],result["status"],result["median_samples_per_second"],flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ("environment","d02","audit","d03","resume-audit","out","wheels"):
        parser.add_argument("--"+n,required=True,type=Path)
    parser.add_argument("--job",required=True,choices=JOBS)
    parser.add_argument("--trial",type=int,choices=(1,2,3),help=argparse.SUPPRESS)
    parser.add_argument("--parent",type=int,help=argparse.SUPPRESS)
    parser.add_argument("--deadline",type=float,help=argparse.SUPPRESS)
    if not __debug__:
        raise RuntimeError("Run without -O")
    run(parser.parse_args())
