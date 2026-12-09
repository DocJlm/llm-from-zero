"""Replay the frozen D02 padding test. No parameter updates and no changes to the fixture."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
import torch

from b_inputs import digest, read
from b_models import construct
from b_probe import save, tensor_sha
from d_cpu_environment import configure

ROOT = Path(__file__).resolve().parents[2]
RECORD = ROOT/"research/first-edition-review/part16-lab110/d02-v1"
BASE = "D64-L4-P2"


def arrays(folder,name):
    path = folder/name
    if digest(path)!=read(folder/"manifest.json")[name]["sha256"]:
        raise ValueError("Damaged file: "+name)
    with np.load(path,allow_pickle=False) as archive:
        return {k:torch.from_numpy(archive[k]) for k in archive.files}


def calculate(net,args,target,micro,divisor):
    net.zero_grad(set_to_none=True)
    for start in range(0,24,micro):
        batch = slice(start,start+micro)
        prediction = net(*(a[batch] for a in args))
        losses = (prediction-target[batch]).square().flatten(1).mean(1)
        invalid = torch.arange(start,start+micro)>=17
        # Keep the mask and input fixed. Only the denominator changes in the negative control.
        (losses.masked_fill(invalid,0).sum()*(1.0/divisor)).backward()
    return {k:p.grad.detach().clone() for k,p in net.named_parameters()}


def compare(actual,reference):
    assert actual.keys()==reference.keys()
    a,b = [torch.cat([items[k].double().flatten() for k in sorted(items)]) for items in (actual,reference)]
    assert torch.isfinite(a).all() and torch.isfinite(b).all() and b.norm()>0
    change=(a-b).abs()
    return dict(relative_l2=float(change.norm()/b.norm()),norm_ratio=float(a.norm()/b.norm()),
                outside=int((change>1e-6+1e-4*b.abs()).sum()),maximum=float(change.max()))


def check(name):
    full = RECORD/f"D02-{name}--B-cpu-full--fp32"
    fourth = arrays(full,"reference-4.npz")
    raw = {k.split("|",1)[1]:v for k,v in fourth.items() if k.startswith("raw|")}
    fifth = arrays(full,"reference-5.npz")
    reference = {k[9:]:v for k,v in fifth.items() if k.startswith("gradient|")}
    args = [fifth[k] for k in sorted(fifth) if k.startswith("batch|arg")]
    target = fifth["batch|target"]
    net = construct(name,101)
    net.load_state_dict(raw,strict=True)
    changed_args = [a.clone() for a in args]
    changed_target = target.clone()
    changed_args[0][17:] = .25
    changed_target[17:] = -.75
    assert not torch.equal(args[0],changed_args[0]) and not torch.equal(target,changed_target)
    records = []
    for mode,micro in (("full",24),("accum",2)):
        folder = RECORD/f"D02-{name}--B-cpu-{mode}--fp32"
        expected = arrays(folder,"candidate-5.npz")
        valid = calculate(net,args,target,micro,17)
        altered = calculate(net,changed_args,changed_target,micro,17)
        wrong = calculate(net,args,target,micro,24)
        correct = compare(valid,reference)
        incorrect = compare(wrong,reference)
        assert all(tensor_sha(v)==tensor_sha(expected["gradient|"+key]) for key,v in valid.items())
        assert all(torch.equal(v,altered[key]) for key,v in valid.items())
        assert correct["relative_l2"]<=1e-4 and correct["outside"]==0
        assert incorrect["relative_l2"]>1e-4 and incorrect["outside"]>0
        assert math.isclose(incorrect["norm_ratio"],17/24,abs_tol=1e-5)
        records.append(dict(model=name,micro=micro,correct=correct,wrong=incorrect,
                            matched_saved=True,changed_padding_same_gradient=True,
                            saved_gradient_sha256=digest(folder/"candidate-5.npz")))
    assert all(torch.equal(net.state_dict()[k],v) for k,v in raw.items())
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all",action="store_true",help="Requires the full repository, not the small reader ZIP")
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    if args.out.exists() or not __debug__:
        raise ValueError("Use a fresh output and run without -O")
    configure()
    names=[BASE]
    if args.all:
        names = ["AE",*[m["id"] for m in read(Path(__file__).with_name("b-layout-v1.json"))["models"]]]
    rows=[]
    for name in names:
        current=check(name)
        print(name,[r["wrong"]["relative_l2"] for r in current],flush=True)
        rows.extend(current)
    save(args.out,dict(valid=17,slots=24,updates=0,comparisons=len(rows),records=rows))


if __name__=="__main__":
    main()
