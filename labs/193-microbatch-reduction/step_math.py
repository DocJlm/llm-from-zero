"""Four pairs of positions. Rebuild both gradients and compare two one-step losses."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inspect_run import oracle

PLAN = HERE / "step_plan.json"
BASE = HERE / "plan.json"
PREVIOUS = HERE / "results.json"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load():
    spec = json.loads(PLAN.read_bytes())
    net = json.loads(BASE.read_bytes())
    if digest(BASE) != spec["network_sha256"] or digest(PREVIOUS) != spec["prior_runs_sha256"]:
        raise ValueError("Lab193 inputs changed")
    for name, bits in net["masks"].items():
        assert bits == unpack(spec["masks"][name])
    return net, spec


def unpack(bits):
    if len(bits) != 8 or any(c not in "01" for c in bits):
        raise ValueError("Use exactly eight 0/1 digits in batch order")
    if '1' not in bits:
        raise ValueError("No active targets. Both means are undefined.")
    return [[int(x), int(y)] for x,y in zip(bits[::2],bits[1::2],strict=True)]


def flat(matrices):
    return [x for m in matrices for row in m for x in row]


def params(net):
    return flat([net["first_weight"], net["second_weight"]])


def replace(net, values):
    assert len(values)==12
    return dict(net, first_weight=[values[:3],values[3:6]],
                second_weight=[values[6:8],values[8:10],values[10:]])


def first(net, mask, rule):
    name = "token_mean" if rule=="positions" else "micro_mean"
    value, grads = oracle(net,mask,name)
    scale = {"positions":1, "batches":1, "four":4, "sum":sum(map(any,mask))}[rule]
    return value*scale, [g*scale for g in flat(grads)]


def means(net,mask):
    return [first(net,mask,r)[0] for r in ("positions","batches")]


def compare(net,bits,lr):
    mask = unpack(bits)
    counts = list(map(sum,mask))
    active = sum(map(bool,counts))
    total = sum(counts)
    a,b = [first(net,mask,r)[1] for r in ("positions","batches")]
    dot = math.fsum(x*y for x,y in zip(a,b))
    cosine = dot/(math.hypot(*a)*math.hypot(*b))
    initial = params(net)
    def step(g):
        changed = [x-lr*y for x,y in zip(initial,g,strict=True)]
        return means(replace(net,changed),mask)
    weights = [[[1,total],[1,active*n]] if keep else None
               for n,row in zip(counts,mask) for keep in row]
    return dict(bits=bits, counts=counts, weights=weights, gradients=[a,b], dot=dot, cosine=cosine,
                flip=[i for i,(x,y) in enumerate(zip(a,b)) if x*y<0 and min(abs(x),abs(y))>1e-9],
                before=means(net,mask), after=[step(a),step(b)])


def trace(net,spec,method,sequence,rule):
    """Use current values at every step, including in the second forward pass."""
    conf = spec["optimizers"][method]
    lr = conf["lr"]
    w = params(net)
    m,v = [0.0]*12, [0.0]*12
    steps=[]
    for t,name in enumerate(sequence,1):
        mask = unpack(spec["masks"][name])
        current = replace(net,w)
        loss,g = first(current,mask,rule)
        step = dict(mask=name,before=w,objective=loss,grad=g)
        if method=="sgd":
            assert conf["weight_decay"]==conf["momentum"]==0
            w = [x-lr*y for x,y in zip(w,g)]
        else:
            assert method=="adamw"
            b1,b2 = conf["betas"]
            m = [b1*x+(1-b1)*y for x,y in zip(m,g)]
            v = [b2*x+(1-b2)*y*y for x,y in zip(v,g)]
            step.update(m=m,v=v)
            w = [x*(1-lr*conf["weight_decay"])-lr*(a/(1-b1**t))/
                 (math.sqrt(b/(1-b2**t))+conf["eps"]) for x,a,b in zip(w,m,v)]
        step.update(after=w,means_after=means(replace(net,w),mask))
        steps.append(step)
    return steps


def sweep(net,spec):
    rows = [compare(net,format(i,"08b"),spec["optimizers"]["sgd"]["lr"]) for i in range(1,256)]
    def close(x,y):
        return math.isclose(x,y,rel_tol=0,abs_tol=2e-13)
    for row in rows:
        a,b = row["gradients"]
        same = len(set(row["counts"])-{0})==1
        assert same==all(close(x,y) for x,y in zip(a,b))
        assert all(row["after"][k][k]<row["before"][k] for k in (0,1))
    return dict(nonempty=len(rows),equal=sum(len(set(r["counts"])-{0})==1 for r in rows),
                signs=sum(bool(r["flip"]) for r in rows),
                negative=[r["bits"] for r in rows if r["dot"]<0],
                both_others_rise=[r["bits"] for r in rows
                    if all(r["after"][1-k][k]>r["before"][k] for k in (0,1))])


def runs(net,spec):
    return {"/".join([method,*seq,rule]):trace(net,spec,method,seq,rule)
            for method in spec["optimizers"] for seq in spec["sequences"] for rule in spec["objectives"]}


def check_record(net,spec,path):
    got = json.loads(path.read_bytes())
    assert got["step_plan"]==digest(PLAN)
    diffs=[]
    def check(a,b):
        if type(a) is dict:
            assert a.keys()==b.keys()
            for k in a:
                check(a[k],b[k])
        elif type(a) is list:
            for x,y in zip(a,b,strict=True):
                check(x,y)
        elif type(a) is float:
            assert type(b) is float and math.isfinite(b)
            diffs.append(abs(a-b))
        else:
            assert a==b
    check(runs(net,spec),got["runs"])
    assert max(diffs)<1e-12
    return dict(traces=len(got["runs"]),numbers=len(diffs),max_diff=max(diffs))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bits",nargs="?",help="e.g. 11100011")
    parser.add_argument("--sweep",action="store_true")
    parser.add_argument("--trace",choices=("sgd","adamw"),help="show the first weight in a two-step experiment")
    parser.add_argument("--check",type=Path,help="compare all update traces with an existing torch JSON")
    args = parser.parse_args()
    net,spec = load()
    try:
        output=compare(net,args.bits if args.bits is not None else spec["masks"]["partial"],spec["optimizers"]["sgd"]["lr"])
    except ValueError as error:
        parser.error(str(error))
    if args.sweep:
        output["summary"]=sweep(net,spec)
    if args.trace:
        output["two_steps"] = {
            key:[dict(mask=s["mask"],gradient=s["grad"][0],weight=s["after"][0]) for s in
                 trace(net,spec,args.trace,["all","partial"],key)]
            for key in spec["objectives"]}
    if args.check:
        output["replay"]=check_record(net,spec,args.check)
    print(json.dumps(output,indent=2,allow_nan=False))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    main()
