"""Check the scalar mask sweep using independent one-process CPU autograd."""
from hashlib import sha256
from importlib import import_module
from itertools import product
import json
from math import fsum, hypot
from pathlib import Path

import torch
from torch.nn import functional as F

calc = import_module("microbatch-angle-20261211")
SOURCE = Path(calc.__file__).with_suffix(".json")


def gradients(plan, bits, objective, weights=None):
    if weights is None:
        weights = (plan["first_weight"],plan["second_weight"])
    w,v = [torch.tensor(m,dtype=torch.float64,requires_grad=True) for m in weights]
    x = torch.tensor(plan["inputs"],dtype=torch.float64)
    y = torch.tensor(plan["labels"])
    logits = torch.tanh(x@w)@v
    losses = F.cross_entropy(logits.reshape(-1,2),y.reshape(-1),reduction="none")
    enabled = torch.tensor(bits,dtype=torch.bool)
    if objective=="token_mean":
        loss = losses[enabled].mean()
    else:
        means = [a[b].mean() for a,b in zip(losses.reshape(4,2),enabled.reshape(4,2)) if b.any()]
        loss = sum(means)
        if objective=="micro_mean":
            loss = loss/len(means)
    loss.backward()
    return float(loss.detach()), [w.grad.tolist(),v.grad.tolist()]


def check():
    torch.set_num_threads(1)
    plan = json.loads(calc.lab.PLAN.read_bytes())
    raw = json.loads(SOURCE.read_bytes())
    assert raw["plan"] == sha256(calc.lab.PLAN.read_bytes()).hexdigest()
    derivatives,errors,angles,values=[],[],[],[]
    for bits in product((0,1),repeat=8):
        if not any(bits):
            continue
        mask = [list(bits[i:i+2]) for i in range(0,8,2)]
        gs=[]
        for objective in plan["objectives"]:
            loss,grad = gradients(plan,bits,objective)
            value,expected = calc.lab.oracle(plan,mask,objective)
            errors.append(abs(loss-value))
            g = calc.flat(grad)
            derivatives.extend(abs(x-y) for x,y in zip(g,calc.flat(expected),strict=True))
            gs.append(g)
            if mask==raw["least_cosine"]["mask"] and objective!="sum_micro_means":
                updated = [torch.tensor(plan[key],dtype=torch.float64)-raw["learning_rate"]*torch.tensor(d,dtype=torch.float64)
                           for key,d in zip(("first_weight","second_weight"),grad)]
                after = [gradients(plan,bits,k,[a.tolist() for a in updated])[0] for k in ("token_mean","micro_mean")]
                label = objective.split("_")[0]
                assert max(abs(x-y) for x,y in zip(after,raw["after_one_step"][label]))<1e-13
                values.append([objective,after])
        a,b,_ = gs
        angles.append(fsum(x*y for x,y in zip(a,b))/(hypot(*a)*hypot(*b)))
    assert len(values)==2 and len(angles)==255 and len(derivatives)==9180 and len(errors)==765
    discrepancy=max(abs(x-y) for x,y in zip(angles,raw["cosines"],strict=True))
    assert max(max(errors),max(derivatives),discrepancy)<1e-13
    return dict(scalar_sha256=sha256(SOURCE.read_bytes()).hexdigest(), torch=str(torch.__version__),
                masks=len(angles),objectives=len(errors),max_loss_diff=max(errors),gradient_entries=len(derivatives),
                max_derivative_diff=max(derivatives),max_cosine_diff=discrepancy,after_one_step=values,
                scope="CPU FP64, single process, one thread. No pipeline transfers measured in this run.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    out=check()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(out,indent=2)+"\n").encode())
    print(out)
