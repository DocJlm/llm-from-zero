"""Exhaust the 255 nonempty masks of the fixed Lab193 scalar network."""
from hashlib import sha256
from itertools import product
import json
from math import exp, fsum, hypot, log1p, tanh
from pathlib import Path
import sys

LAB = Path(__file__).resolve().parents[2]/"labs/193-microbatch-reduction"
sys.path.insert(0,str(LAB))
import inspect_run as lab


def flat(tensors):
    return [x for matrix in tensors for row in matrix for x in row]


def losses(params, plan, mask):
    # A binary cross entropy can be written as softplus(other score - correct score).
    all_terms, means = [], []
    for batch, enabled in enumerate(mask):
        terms=[]
        for t,use in enumerate(enabled):
            if not use:
                continue
            x,y = plan["inputs"][batch][t]
            gold = plan["labels"][batch][t]
            hidden = [tanh(x*params[j]+y*params[j+3]) for j in range(3)]
            margin = fsum(h*(params[7+2*j-gold]-params[6+2*j+gold]) for j,h in enumerate(hidden))
            terms.append(log1p(exp(margin)))
        if terms:
            all_terms.extend(terms)
            means.append(fsum(terms)/len(terms))
    if not all_terms:
        raise ValueError("No active targets")
    return fsum(all_terms)/len(all_terms),fsum(means)/len(means),fsum(means)


def check(plan, params, mask):
    outputs = [lab.oracle(plan,mask,k) for k in ("token_mean","micro_mean","sum_micro_means")]
    a,b,s = [flat(deriv) for _,deriv in outputs]
    sizes = [sum(m) for m in mask if any(m)]
    values = losses(params,plan,mask)
    assert max(abs(value-pair[0]) for value,pair in zip(values,outputs,strict=True))<2e-14
    assert max(abs(x*len(sizes)-y) for x,y in zip(b,s))<2e-14
    errors=[]
    delta=1e-5
    for i in range(len(params)):
        shifted=params.copy()
        shifted[i]=params[i]+delta
        high=losses(shifted,plan,mask)
        shifted[i]=params[i]-delta
        low=losses(shifted,plan,mask)
        for k,g in enumerate((a,b,s)):
            errors.append(abs((high[k]-low[k])/(2*delta)-g[i]))
    assert max(errors)<1e-8
    dot=fsum(x*y for x,y in zip(a,b))
    cosine=dot/(hypot(*a)*hypot(*b))
    equal=max(abs(x-y) for x,y in zip(a,b))<1e-12
    assert equal==(len(set(sizes))==1)
    if not equal:
        assert abs(cosine)<1-1e-7
    flip=[i for i,(x,y) in enumerate(zip(a,b)) if x*y<0 and min(abs(x),abs(y))>1e-9]
    return dict(mask=mask,token=a,micro=b,losses=values,equal=equal,cosine=cosine,flip=flip,
                dot=dot,derivative_error=max(errors))


def run():
    plan=json.loads(lab.PLAN.read_bytes())
    previous=lab.verify(LAB/"results.json",plan)
    params=flat([plan["first_weight"],plan["second_weight"]])
    rows = [check(plan,params,[list(bits[i:i+2]) for i in range(0,8,2)])
            for bits in product((0,1),repeat=8) if any(bits)]
    assert len(rows)==255
    baseline=next(row for row in rows if row["mask"]==plan["masks"]["partial"])
    assert baseline["flip"]==[3,4]
    minimum=min(rows,key=lambda row:row["cosine"])
    before=minimum["losses"]
    steps={}
    lr=0.01
    for key in ("token","micro"):
        updated=[x-lr*g for x,g in zip(params,minimum[key],strict=True)]
        steps[key]=losses(updated,plan,minimum["mask"])[:2]
    assert steps["token"][0]<before[0]<steps["micro"][0]
    assert steps["micro"][1]<before[1]<steps["token"][1]
    return dict(plan=sha256(lab.PLAN.read_bytes()).hexdigest(),prior=previous,nonempty=len(rows),
                equal=sum(r["equal"] for r in rows),flip=sum(bool(r["flip"]) for r in rows),
                negative_dot=sum(r["dot"]<0 for r in rows),partial=baseline,least_cosine=minimum,
                learning_rate=lr,after_one_step=steps,central_differences=len(rows)*3*len(params),
                max_error=max(r["derivative_error"] for r in rows),
                cosines=[r["cosine"] for r in rows],
                scope="Lexicographic eight-bit masks 00000001 through 11111111. Scalar arithmetic only. The minimum was selected after examining this finite set. No new process or hardware measurements.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    report=run()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print({k:v for k,v in report.items() if k not in ("cosines","partial")})
