"""Compare a continuous first-stage training run with a fresh process restored at update seven."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import torch

from b_first_train import LAB, ROUTES, Training, digest, job_table, read, save_json, setup, tensor_sha


def same(left,right):
    if isinstance(left,torch.Tensor):
        return isinstance(right,torch.Tensor) and left.dtype==right.dtype and torch.equal(left,right)
    if isinstance(left,dict):
        return left.keys()==right.keys() and all(same(v,right[k]) for k,v in left.items())
    if isinstance(left,(tuple,list)):
        return type(left) is type(right) and len(left)==len(right) and all(same(a,b) for a,b in zip(left,right))
    return left==right


def trace(folder):
    r=read(folder/"report.json")
    assert digest(folder/"trace.jsonl")==r["trace_sha256"]
    return [json.loads(line) for line in (folder/"trace.jsonl").read_bytes().splitlines()]


def checkpoint(folder,step):
    name=f"step-{step:04d}.pt"
    assert digest(folder/name)==read(folder/"report.json")["checkpoints"][name]
    return torch.load(folder/name,map_location="cpu",weights_only=True)


def run(route,gates,out):
    job="R-"+route
    out.mkdir(parents=True,exist_ok=False)
    start,part,finish=[out/name for name in ("continuous","prefix","resumed")]
    def execute(dest,*opts):
        subprocess.run([sys.executable,"-B","-X","utf8",str(LAB/"b_first_train.py"),"--job",job,
                        "--gates",str(gates),"--out",str(dest),*opts],check=True)
    execute(start)
    execute(part,"--stop-at","7")
    execute(finish,"--resume",str(part/"step-0007.pt"))
    one=trace(start)
    prefix,reloaded=trace(part),trace(finish)
    assert [r["step"] for r in one]==list(range(1,21)) and len(prefix)==7 and len(reloaded)==13
    assert prefix+reloaded==one
    assert same(checkpoint(start,0),checkpoint(part,0))
    assert same(checkpoint(start,20),checkpoint(finish,20))
    for a,b,step in ((start,part,0),(start,finish,20)):
        name=f"probe-{step:04d}.npy"
        assert np.array_equal(np.load(a/name),np.load(b/name))
    bound=read(start/"report.json")["binding"]
    exercise={}
    if route=="KL":
        # Compare two forward passes without consuming a training step in either run.
        setup(101)
        trainer=Training(job_table()[job],gates)
        trainer.restore(part/"step-0007.pt")
        idx=torch.randint(len(trainer.images),(24,),generator=trainer.streams["indices"])
        stream=trainer.streams["posterior"]
        correct=torch.randn((24,4,8,8),generator=stream)
        stream.set_state(checkpoint(part,0)["streams"]["posterior"])
        reset=torch.randn((24,4,8,8),generator=stream)
        with torch.inference_mode():
            results=[float(trainer.model(trainer.images[idx],noise)[1]) for noise in (correct,reset)]
        assert tensor_sha(idx)==one[7]["indices"] and tensor_sha(correct)==one[7]["posterior"]
        assert tensor_sha(reset)==one[0]["posterior"] and tensor_sha(reset)!=tensor_sha(correct)
        assert results[0]==one[7]["loss"]
        exercise=dict(held_fixed="step-7 raw parameters and step-8 image indices",indices=idx.tolist(),
                      correct_posterior_sha256=tensor_sha(correct),reset_posterior_sha256=tensor_sha(reset),
                      correct_loss=results[0],reset_loss=results[1],additional_optimizer_updates=0)
    if route=="VQ":
        before=checkpoint(part,7)["vq_usage"]
        count=torch.tensor(one[7]["code_counts"])
        assert int(before.sum())==7*24*64 and count.sum()==24*64
        total=torch.tensor([r["code_counts"] for r in one]).sum(0)
        assert torch.equal(total,checkpoint(finish,20)["vq_usage"])
        exercise=dict(positions_through_7=int(before.sum()),positions_in_step_8=int(count.sum()),
                      cumulative_after_8=int((before+count).sum()),positions_through_20=int(total.sum()),
                      used_codes_through_20=int((total>0).sum()),histogram=total.tolist())
    report=dict(job=job,binding=bound,passed=True,matched_steps=20,actual_optimizer_updates=40,
                before_resume=7,after_resume=13,equal_step_fields=list(one[0]),final_full_state_equal=True,
                fixed_output_sha256=digest(finish/"probe-0020.npy"),continuous_trace_sha256=digest(start/"trace.jsonl"),
                step8=one[7],exercise=exercise)
    save_json(out/"report.json",report)
    print(job,"20 matched steps; step 8 loss",one[7]["loss"],flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--route",choices=ROUTES,required=True)
    for flag in ("gates","out"):p.add_argument("--"+flag,type=Path,required=True)
    a=p.parse_args()
    run(a.route,a.gates,a.out)
