"""Read saved measurements or check newly generated reports. Python standard library only."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = ROOT/"research/reading"
TRAIN = DATA/"glm-windows-20261211.json"
PAIR = DATA/"glm-replicas-20261211.json"
CACHE = DATA/"glm-cache-20261211.json"
PLAN = HERE/"plan.json"


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def summary(train=TRAIN, pair=PAIR, cache=CACHE):
    plan = read(PLAN)
    runs,ddp,kv = read(train),read(pair),read(cache)
    assert sha(PLAN)==runs["plan"]==ddp["plan"]==kv["plan"]
    for name,value in plan["design_sha256"].items():
        assert value==sha(ROOT/"labs"/name/"RESEARCH-DESIGN-V1.md")
    assert runs["code"]=={k:sha(HERE/k) for k in ("infilling.py","short_train.py")}
    assert ddp["script"]==sha(HERE/"two_replicas.py")
    assert kv["code"]==sha(ROOT/"labs/128-chatglm-context-budget/cache_steps.py")
    traces = {}
    for seed in plan["seeds"]:
        group = runs["runs"][str(seed)]
        assert set(group)==set(plan["tracks"])
        assert len({group[k]["initial"] for k in ("left","shuffle")})==1
        assert len({group[k]["initial"] for k in ("baseline","egs","input-lr")})==1
        for track,row in group.items():
            assert row["parameters"]==(867840 if track in ("left","shuffle") else 901376)
            assert row["resume"]==dict(repeated_windows=4,identical=True)
            assert row["middle"]!=row["final"] and len(row["steps"])==8
            for j,step in enumerate(row["steps"]):
                assert step["ids"]==list(range(4*j,4*j+4))
                assert step["D"]==sum(plan["rows"][i]["D"] for i in step["ids"])==plan["windows"][j]
                assert step["total"]==sum(plan["windows"][:j+1])
                assert math.isclose(step["nll_sum"]/step["D"],step["mean"],rel_tol=1e-6)
                assert step["finite"] and step["window"]==j+1
                assert math.isclose(step["lr"]["word"],2e-6*(j+1)*(.1 if track=="input-lr" else 1.))
                assert math.isclose(math.hypot(*step["grad"].values()),step["global_norm"],rel_tol=2e-6)
                assert all(math.isclose(v*step["clip"],step["clipped"][k],rel_tol=2e-6) for k,v in step["grad"].items())
                if track=="egs":
                    assert math.isclose(step["hooks"]["scaled"],step["hooks"]["incoming"]*.1,rel_tol=2e-6)
        a,b,c=[group[key]["steps"][0] for key in ("baseline","egs","input-lr")]
        assert a["grad"]==c["grad"] and a["mean"]==b["mean"]==c["mean"]
        assert math.isclose(b["grad"]["word"],a["grad"]["word"]*.1,rel_tol=1e-6)
        assert a["grad"]["anchor"]==b["grad"]["anchor"]
        leak=group["shuffle"]["leakage"]
        assert leak["valid"]["layer_max_abs"]==[0.]*4 and not leak["valid"]["logit_max_abs"]
        bad=leak["leaky"]["layer_max_abs"]
        assert not bad[0] and bad[1]>0
        traces[seed]=dict(leak=bad, tracks=[
            [[s["grad"]["word"],s["clipped"]["word"],s["update"]["word"],s["clip"]]
             for s in group[k]["steps"]] for k in ("baseline","egs","input-lr")])
    counts=[]
    assert len(ddp["rows"])==40 and ddp["updates"]==0
    for i,row in enumerate(ddp["rows"]):
        j=i%8
        assert row["track"]==plan["tracks"][i//8] and row["window"]==j+1
        sizes=[sum(r["D"] for r in plan["rows"][j*4+b:j*4+b+2]) for b in (0,2)]
        assert row["local_targets"]==sizes and row["global"]["max_abs"]<1e-10
        assert (row["local"]["max_abs"]<1e-10)==(sizes[0]==sizes[1])
        if i<8:
            counts.append(sizes)
    cache_rows=[]
    assert len(kv["rows"])==4
    for row,condition in zip(kv["rows"],[(n,g) for n in (8,32) for g in (2,4)],strict=True):
        n,g=condition
        assert (row["prompt"],row["groups"])==condition and len(row["steps"])==3
        assert row["generated"]==[r["output"] for r in row["steps"]]
        for i,s in enumerate(row["steps"]):
            assert s["cached"]==n+i and s["input_count"]==(1 if i else n)
            assert s["bytes_fp64"]==2*2*(n+i)*g*4*8
            assert max(s["logit_error"], s["cache_error"])<1e-10
            assert (s["wrong_offset_error"]>1e-10 if i else s["wrong_offset_error"] is None)
        cache_rows.append(row["generated"])
    return dict(counts=counts, traces=traces, tokens=cache_rows)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    for key,path in [("train",TRAIN),("pair",PAIR),("cache",CACHE)]:
        parser.add_argument("--"+key,type=Path,default=path)
    parser.add_argument("--seed",type=int,choices=(17,29,43),default=17)
    parser.add_argument("--window",type=int,choices=range(1,9),default=1)
    args=parser.parse_args()
    data=summary(args.train,args.pair,args.cache)
    sample=data["traces"][args.seed]
    print("Left/right targets",data["counts"][args.window-1])
    print("Future input perturbation with incorrect mask",sample["leak"])
    print("Track: raw gradient, clipped gradient, update, clipping factor")
    for name,track in zip(("baseline","egs","input-lr"),sample["tracks"]):
        print(name,track[args.window-1])
    print("Generated IDs for (8,2), (8,4), (32,2), (32,4)",data["tokens"])
