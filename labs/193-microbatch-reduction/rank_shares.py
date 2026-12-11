"""Count each effective target and verify the two-rank traces. Python standard library only."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
from inspect_run import oracle

PLAN=HERE/"share_plan.json"
SPEC=json.loads(PLAN.read_bytes())
NETWORK=HERE/SPEC["network"]
OLD=ROOT/"research/reading/picotron-buckets-20261211.json"
SAVED=ROOT/"research/reading/rank-shares-20261211.json"
RULES=SPEC["rules"]
assert sha256(NETWORK.read_bytes()).hexdigest()==SPEC["network_sha256"]
NET=json.loads(NETWORK.read_bytes())


def coefficients(bits):
    if not isinstance(bits,str) or len(bits)!=8 or set(bits)-set("01"):
        raise ValueError("Use exactly eight binary digits")
    counts=[bits[i:i+2].count("1") for i in range(0,8,2)]
    local=[sum(counts[b] for b in batches) for batches in SPEC["assignment"]]
    total=sum(local)
    active=sum(n>0 for n in counts)
    if not total:
        return local,counts,{}
    denoms={rule:[] for rule in RULES}
    for i,bit in enumerate(bits):
        for name,d in zip(RULES,(total,active*counts[i//2],2*local[i//4]),strict=True):
            denoms[name].append(d if bit=="1" else 0)
    return local,counts,denoms


def basis():
    rows=[]
    for i in range(8):
        mask=[[int(a==i),int(a+1==i)] for a in range(0,8,2)]
        value,grads=oracle(NET,mask,"token_mean")
        rows.append([value]+[g for m in grads for row in m for g in row])
    return rows


def calculate(bits,terms):
    local,counts,weights=coefficients(bits)
    result=dict(bits=bits,valid=local,per_batch=counts,rules={})
    for rule,ds in weights.items():
        # A local term is twice its global coefficient because the reduction takes a mean.
        def evaluate(indices,multiplier):
            return [math.fsum(multiplier*terms[i][j]/ds[i] for i in indices if ds[i]) for j in range(13)]
        total=evaluate(range(8),1)
        first=[evaluate(range(start,start+2),2) for start in (0,4)]
        before=[evaluate(range(start,start+4),2) for start in (0,4)]
        shares=[sum((Fraction(1,d) for d in ds[k:k+4] if d),Fraction()) for k in (0,4)]
        result["rules"][rule]=dict(denominators=ds,shares=[str(x) for x in shares],
            no_sync=[a[1:] for a in first],local_loss=[a[0] for a in before],
            local_grad=[a[1:] for a in before],loss=total[0],grad=total[1:])
    return result


def difference(a,b):
    if isinstance(a,list):
        return max(difference(x,y) for x,y in zip(a,b,strict=True))
    if type(a) not in (int,float) or type(b) not in (int,float) or not math.isfinite(a) or not math.isfinite(b):
        raise ValueError("Expected finite numbers")
    return abs(a-b)


def verify(file):
    data=json.loads(file.read_bytes())
    assert data["plan"]==sha256(PLAN.read_bytes()).hexdigest()
    assert data["backend"]=="gloo" and data["world_size"]==2 and data["optimizer_steps"]==0
    assert data["rank_agreement"] and data["dtype"]=="float64"
    assert data["skipped"]==["00000000"]
    terms=basis()
    groups=Counter()
    flips=Counter()
    largest=0.0
    checks=0
    assert len(data["cases"])==255
    for m in range(1,256):
        bits=f"{m:08b}"
        ref=calculate(bits,terms)
        got=data["cases"][bits]
        assert ref["valid"]==got["valid"] and sorted(got["rules"])==sorted(RULES)
        a,b=ref["valid"]
        groups["one_empty" if min(a,b)==0 else "same_size" if a==b else "unequal"]+=1
        for key,expected in ref["rules"].items():
            actual=got["rules"][key]
            assert set(actual)=={"grad","loss","no_sync","local_loss"}
            for field,values in actual.items():
                largest=max(largest,difference(values,expected[field]))
            checks+=len(actual["grad"])
            assert len(actual["grad"])==12
        pos,mb,rank=[got["rules"][n]["grad"] for n in RULES]
        if a==b:
            assert difference(pos,rank)<1e-12
        if min(a,b)==0:
            assert difference(pos,[2*x for x in rank])<1e-12
        for k,g in [("batches",mb),("ranks",rank)]:
            if any(x*y<0 and min(abs(x),abs(y))>1e-9 for x,y in zip(pos,g,strict=True)):
                flips[k]+=1
    assert largest<SPEC["tolerance"]["fp64"] and checks==9180
    assert sha256(OLD.read_bytes()).hexdigest()==SPEC["picotron_sha256"]
    older=json.loads(OLD.read_bytes())
    assert older["network"]==SPEC["network_sha256"]
    seen=set()
    errors={"fp64":0.0,"fp32":0.0}
    log_error=0.0
    for row in older["rows"]:
        key=(row["bits"],row["rule"],row["dtype"],tuple(row["sizes"]))
        assert key not in seen
        seen.add(key)
        got=data["cases"][row["bits"]]
        assert got["valid"]==row["valid"]
        g=got["rules"][row["rule"]]
        kind={"torch.float64":"fp64","torch.float32":"fp32"}[row["dtype"]]
        errors[kind]=max(errors[kind],difference(g["grad"],row["grad"]),
                         difference(g["no_sync"],row["unsynced"]),difference(g["local_loss"],row["local_loss"]))
        log_error=max(log_error,difference(g["loss"],row["log"]))
    assert seen=={(b,r,t,s) for b in SPEC["compare_cases"] for r in RULES
                  for t in ("torch.float64","torch.float32") for s in ((12,),(6,6))}
    assert all(errors[k]<SPEC["tolerance"][k] for k in errors) and log_error<SPEC["tolerance"]["fp32"]
    return dict(groups=dict(groups),any_flip=dict(flips),gradients=checks,max_error=largest,
                picotron_rows=len(seen),vs_picotron=errors,fp32_log_max_diff=log_error)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bits",nargs="?",default="11110000")
    parser.add_argument("--check",nargs="?",const=SAVED,type=Path)
    args=parser.parse_args()
    try:
        output=calculate(args.bits,basis())
    except ValueError as exc:
        parser.error(str(exc))
    for item in output["rules"].values():
        item["local_first"]=[g[0] for g in item.pop("local_grad")]
        item["first"]=item.pop("grad")[0]
        item.pop("no_sync")
    if args.check:
        output["verify"]=verify(args.check)
    print(json.dumps(output,indent=2,allow_nan=False))
