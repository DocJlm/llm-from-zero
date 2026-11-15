"""Check CPU construction and reproduce a 20-step training trajectory across a process exit at step 7."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import torch

from b_train import LAB, Training, file_hash, job_table, read, write


def same_tree(left,right):
    if isinstance(left,torch.Tensor):
        return isinstance(right,torch.Tensor) and left.dtype==right.dtype and torch.equal(left,right)
    if isinstance(left,dict):
        return isinstance(right,dict) and left.keys()==right.keys() and all(same_tree(v,right[k]) for k,v in left.items())
    if isinstance(left,(tuple,list)):
        return type(left) is type(right) and len(left)==len(right) and all(same_tree(a,b) for a,b in zip(left,right))
    return left==right


def trace(directory):
    report=read(directory/"report.json")
    assert file_hash(directory/"trace.jsonl")==report["trace_sha256"]
    return [json.loads(s) for s in (directory/"trace.jsonl").read_bytes().splitlines()]


def diagnose_adam(job, checkpoint, expected):
    correct=Training(job)
    correct.restore(checkpoint)
    control=Training(job)
    control.restore(checkpoint)
    control.optimizer.state.clear()
    observed=correct.step(details=True)
    altered=control.step(details=True)
    assert observed==expected
    agreed=["index_sha256","time_sha256","noise_sha256","loss","gradient_sha256","pre_clip_norm"]
    assert all(observed[k]==altered[k] for k in agreed)
    assert observed["raw_sha256"]!=altered["raw_sha256"]
    difference=max(float((a.detach()-b.detach()).abs().max()) for a,b in zip(correct.model.parameters(),control.model.parameters(),strict=True))
    return dict(changed="Only Adam state cleared after restoring step 7", step=8,
                matching_fields=agreed,correct=observed,reset_adam=altered,max_raw_parameter_difference=difference,
                additional_optimizer_updates=2)


def main(task,out):
    out.mkdir(parents=True,exist_ok=True)
    jobs=job_table()
    gate="B00-"+task
    name="B06-"+task
    dest=out/name
    dest.mkdir(exist_ok=False)
    def launch(job,target,*args):
        with (dest/(target.name+".log")).open("xb") as stream:
            subprocess.run([sys.executable,"-B","-X","utf8",str(LAB/"b_train.py"),"--job",job,
                            "--out",str(target),"--checks",str(out),*map(str,args)],check=True,stdout=stream,stderr=subprocess.STDOUT)
    gate_dir=out/gate
    if not gate_dir.exists():
        launch(gate,gate_dir)
    job=jobs[name]
    continuous,prefix,resumed=[dest/n for n in ("continuous","prefix","resumed")]
    middle=job["interrupted_updates"]
    end=job["continuous_updates"]
    launch(name,continuous)
    launch(name,prefix,"--stop-at",middle)
    checkpoint=prefix/f"step-{middle:04d}.pt"
    launch(name,resumed,"--resume",checkpoint)
    a=trace(continuous)
    first,after=trace(prefix),trace(resumed)
    assert len(first)==middle and len(after)==end-middle==job["resumed_updates"] and len(a)==end
    assert a==first+after and [r["step"] for r in a]==list(range(1,end+1))
    before,restored=read(continuous/"report.json"),read(resumed/"report.json")
    assert restored["parent_checkpoint_sha256"]==file_hash(checkpoint)
    assert restored["raw_probe_sha256"]==before["raw_probe_sha256"] and restored["ema_probe_sha256"]==before["ema_probe_sha256"]
    final=f"step-{end:04d}.pt"
    left,right=[torch.load(d/final,map_location="cpu",weights_only=True) for d in (continuous,resumed)]
    assert same_tree(left,right) and left["completed"]==end
    control=diagnose_adam(job,checkpoint,after[0])
    write(dest/"adam-control.json",control)
    write(dest/"report.json",dict(job=name,passed=True,binding=before["binding"],interrupted_at=middle,
          continuous_updates=end,resumed_updates=len(after),matched_steps=len(a),diagnostic_optimizer_updates=2*end,
          final_raw_ema_adam_rng_exact=True,checked_checkpoint_fields=sorted(left),
          raw_probe_sha256=before["raw_probe_sha256"],ema_probe_sha256=before["ema_probe_sha256"],
          reset_adam_max_parameter_difference=control["max_raw_parameter_difference"],extra_control_updates=2))
    print(name,len(a),before["probe_raw_loss"],control["max_raw_parameter_difference"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--task",choices=("B1","B2"),required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    main(args.task,args.out)
