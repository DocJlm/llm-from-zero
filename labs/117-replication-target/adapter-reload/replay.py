"""Recompute the saved answers and the predictions of four explicit mechanisms with the standard library."""
import argparse
from collections import Counter
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path
import struct

HERE=Path(__file__).resolve().parent
PLAN=HERE/"plan.json"
CHALLENGE=HERE.parent/"probe-null-direction.json"
REPORT=HERE/"results.json"
PLAN_SHA="684d869514bd7ed87bbf4fb3be0a741c22510b3453c1028e668acfdb27725aec"
CHALLENGE_SHA="6e8b0485838cde4037d544c7208d5be0186a69d7d3c506de319c57a6c19e558d"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def sources():
    assert digest(PLAN)==PLAN_SHA and digest(CHALLENGE)==CHALLENGE_SHA
    plan=json.loads(PLAN.read_bytes())
    simple=plan["fixtures"]["simple"]
    zero=deepcopy(simple)
    zero["B"]=[["0"]]
    return plan,dict(simple=simple,zero=zero,challenge=json.loads(CHALLENGE.read_bytes()))


def cases(plan):
    for case in product(*plan["grid"].values()):
        yield dict(zip(plan["grid"],case,strict=True))


def exact(data):
    def mv(matrix,vec):
        return [sum(F(c)*v for c,v in zip(row,vec,strict=True)) for row in matrix]
    result=[]
    for row in data["X"]:
        x=list(map(F,row))
        base=[v+F(b) for v,b in zip(mv(data["W"],x),data["bias"],strict=True)]
        delta=[v*F(data["alpha"],data["rank"]) for v in mv(data["B"],mv(data["A"],x))]
        result.append(dict(x=x,base=base,delta=delta))
    return result


def cast(value,dtype):
    if dtype=="float64":
        return float(value)
    assert dtype=="float32"
    return struct.unpack("<f",struct.pack("<f",float(value)))[0]


def predict(inputs,dtype,copies=1,changed=False):
    return [[cast(base+copies*add+(r["x"][0] if changed and i==0 else 0),dtype)
             for i,(base,add) in enumerate(zip(r["base"],r["delta"],strict=True))] for r in inputs]


def compare(actual,reference,tol):
    flags=[]
    for row,ref in zip(actual,reference,strict=True):
        pairs=list(zip(row,ref,strict=True))
        assert all(type(a) in (int,float) and math.isfinite(a) for a,_ in pairs)
        flags.append([abs(a-e)<=tol["atol"]+tol["rtol"]*abs(e) for a,e in pairs])
    return flags


def all_ok(flags):
    return all(all(row) for row in flags)


def replay(path):
    plan,fixtures=sources()
    report=json.loads(path.read_bytes())
    assert report["plan"]==PLAN_SHA and report["challenge"]==CHALLENGE_SHA
    assert report["runtime"]==plan["runtime"] and report["upstream"]==plan["pins"]
    assert report["collector"]==digest(HERE/"collect.py")
    totals=Counter()
    rows=[]
    for case,entry in zip(cases(plan),report["groups"],strict=True):
        assert entry["case"]==case
        merged=case["merge_weights"] and case["save_mode"]=="eval"
        assert entry["merged"] is merged
        assert entry["keys"]==["bias","lora_A","lora_B","weight"] and entry["adapter_keys"]==["lora_A","lora_B"]
        assert entry["shares_storage"] and entry["clone_unchanged"]
        assert entry["live_changed"] is (merged and case["fixture"]!="zero")
        data=fixtures[case["fixture"]]
        inputs=exact(data)
        dtype=case["dtype"]
        tol=plan["tolerance"][dtype]
        target=predict(inputs,dtype)
        assert all_ok(compare(entry["source"],target,tol))
        assert set(entry["runs"])==set(plan["paths"])
        for name in plan["paths"]:
            run=entry["runs"][name]
            partial=name in ("adapter","wrong")
            assert run["missing"]==(["bias","weight"] if partial else []) and run["unexpected"]==[]
            assert run["strict"] is (not partial)
            copies={"full":1+int(merged),"adapter":1,"wrong":1,"dense":int(merged)}[name]
            expected=predict(inputs,dtype,copies,name=="wrong")
            passes=[]
            for operation,out in zip(plan["operations"],run["observations"],strict=True):
                assert out["operation"]==operation
                should_merge=operation.startswith("eval") and case["merge_weights"]
                assert out["merged"] is (None if name=="dense" else should_merge)
                flags=compare(out["output"],target,tol)
                assert flags==out["within"]
                assert all_ok(compare(out["output"],expected,tol)),(case,name,operation)
                passes.append([all(r) for r in flags])
                totals["observations"]+=1
            ok=all(all(x) for x in passes)
            totals[name+"_paths"]+=1
            totals[name+"_matched"]+=int(ok)
            rows.append(dict(**case,path=name,merged=merged,matches=ok,passes=passes,
                             initial=run["observations"][0]["output"],reference=target))
    assert len(rows)==192 and totals["observations"]==960
    return dict(totals=dict(totals),rows=rows)


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture",choices=["simple","zero","challenge"],default="simple")
    parser.add_argument("--path",choices=["full","adapter","wrong","dense"],default="full")
    parser.add_argument("--mode",choices=["train","eval"],default="eval")
    parser.add_argument("--disable-merge",action="store_true")
    parser.add_argument("--transposed",action="store_true")
    parser.add_argument("--float32",action="store_true")
    parser.add_argument("--report",type=Path,default=REPORT)
    args=parser.parse_args()
    if args.report.resolve()==REPORT:
        assert digest(REPORT)==(HERE/"results.sha256").read_text("ascii").strip()
    summary=replay(args.report)
    query=dict(fixture=args.fixture,path=args.path,save_mode=args.mode,merge_weights=not args.disable_merge,
               fan_in_fan_out=args.transposed,dtype="float32" if args.float32 else "float64")
    row,=[r for r in summary["rows"] if all(r[k]==v for k,v in query.items())]
    print(json.dumps(dict(selected=row,all_counts=summary["totals"]),indent=2))


if __name__=="__main__":
    main()
