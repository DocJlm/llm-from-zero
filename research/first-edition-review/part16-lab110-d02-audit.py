"""Independent NumPy audit of D02. Recalculate the two different gradient criteria."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/"labs/110-diffusion-transformer"
BASE = HERE/"part16-lab110"
CASES = BASE/"d02-v1"
PROFILES = ("B-cpu-full","B-cpu-accum")


def read(p):
    return json.loads(p.read_bytes())


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def files(root):
    entries = read(root/"manifest.json")
    assert set(entries)=={p.name for p in root.iterdir()}-{"manifest.json"}
    for name,row in entries.items():
        path = root/name
        assert path.stat().st_size==row["bytes"] and digest(path)==row["sha256"]
    return entries


def compare(ref,run):
    assert ref.keys()==run.keys() and ref
    n,bad,changed,worst = 0,0,0,0.
    where = None
    sums,squared = [],[]
    for key,x in ref.items():
        y = run[key]
        assert x.shape==y.shape and x.dtype==y.dtype==np.float32
        assert np.isfinite(x).all() and np.isfinite(y).all()
        a,b = x.astype(np.float64),y.astype(np.float64)
        delta = np.abs(b-a)
        n += x.size
        bad += int(np.count_nonzero(delta>1e-6+1e-4*np.abs(a)))
        changed += int(np.count_nonzero(a!=b))
        sums.append(float(np.sum(a*a)))
        squared.append(float(np.sum(delta*delta)))
        if float(delta.max())>worst:
            worst = float(delta.max())
            index = np.unravel_index(int(delta.argmax()),delta.shape)
            where = dict(name=key,index=[int(i) for i in index],ref=float(a[index]),candidate=float(b[index]))
    relative = math.sqrt(math.fsum(squared))/max(math.sqrt(math.fsum(sums)),1e-12)
    return dict(elements=n,outside=bad,different=changed,max_abs=worst,relative_l2=relative,largest=where)


def groups(path):
    values={}
    with np.load(path,allow_pickle=False) as data:
        for key in data.files:
            kind,param = key.split("|",1)
            values.setdefault(kind,{})[param]=data[key]
    return values


def verify_job(job):
    folder = CASES/job["id"]
    env = BASE/"environment-v2"/("D01-"+job["environment"])
    files(env)
    manifest = files(folder)
    identity = read(folder/"identity.json")
    assert identity["dependency_sha256"]==digest(env/"manifest.json")
    assert identity["environment"]==read(env/"identity.json")
    assert identity["source_sha256"]==digest(LAB/"d_cpu_compare.py")
    for path,h in {**identity["b_inputs"],**identity["environment"]["sources"]}.items():
        assert digest(ROOT/path)==h
    plan = read(folder/"plan.json")
    result = read(folder/"result.json")
    assert plan["job"]==job and result["job"]==job["id"] and result["status"]=="completed"
    assert result["reference_updates"]==result["candidate_updates"]==4 and result["padded_tests"]==2
    log=[json.loads(x) for x in (folder/"rank0.jsonl").read_bytes().splitlines()]
    events={(e["phase"],e["step"]):e for e in log if "step" in e}
    assert len(events)==10
    steps = []
    for pos,record in enumerate(result["tests"],1):
        pairs = [folder/f"{side}-{pos}.npz" for side in ("reference","candidate")]
        ref,run = [groups(p) for p in pairs]
        batch=ref.pop("batch")
        info=read(folder/f"batch-{pos}.json")
        assert info["valid"]==record["valid"]==(24 if pos<5 else 17)
        assert info["u"]==pos-1 and len(set(info["ids"]))==24
        for label,h in enumerate(info["argument_hashes"]):
            assert sha256(batch[f"arg{label}"].tobytes()).hexdigest()==h
        assert sha256(batch["target"].tobytes()).hexdigest()==info["target_sha256"]
        if pos==5:
            assert set(ref)=={"gradient"} and all(np.isfinite(a).all() for a in batch.values())
        else:
            assert set(ref)==({"gradient","raw","adam"} if job["model"]=="AE" else {"gradient","raw","adam","ema"})
            for data in (ref,run):
                assert all(a.item()==pos for k,a in data["adam"].items() if k.endswith("/step"))
                if "position" in data["raw"]:
                    assert np.array_equal(data["raw"]["position"],data["ema"]["position"])
        for side,data,file in zip(("reference","candidate"),(ref,run),pairs,strict=True):
            e=events[side,pos]
            assert manifest[file.name]["sha256"]==e["sha256"]
            assert e["micro"]*e["microbatches"]==24 and e["updated"]==(pos<5)
            assert e["micro"]==(1 if side=="reference" else identity["environment"]["profile"]["microbatch"])
            assert not e["missing"] and e["zero_tensors"]==sum(not np.any(v) for v in data["gradient"].values())
            assert math.isclose(e["loss"],math.fsum(e["individual_losses"][:info["valid"]])/info["valid"],rel_tol=1e-14)
        assert set(ref)==set(run)==set(record["metrics"])
        checked={}
        for kind in ref:
            stats=compare(ref[kind],run[kind])
            expected=record["metrics"][kind]["total"]
            for key in ("elements","different","outside","max_abs","relative_l2"):
                assert math.isclose(stats[key],expected[key],rel_tol=1e-11,abs_tol=1e-18),(file,key,stats[key],expected[key])
            checked[kind]=stats
        g=checked["gradient"]
        passed=g["outside"]==0 and g["relative_l2"]<=1e-4
        assert passed==record["gradient_pass"]
        steps.append(dict(step=pos,valid=info["valid"],passed=passed,results=checked,
                          reference_sha256=manifest[pairs[0].name]["sha256"],batch_sha256=digest(folder/f"batch-{pos}.json")))
    assert len(steps)==5 and result["gradient_pass"]==all(t["passed"] for t in steps)
    return dict(model=job["model"],environment=job["environment"],manifest_sha256=digest(folder/"manifest.json"),
                passed=result["gradient_pass"],steps=steps)


def audit(selected):
    plan = read(LAB/"d-plan-v1.json")
    jobs=[j for j in plan["jobs"] if j["group"]=="D02" and j["environment"] in PROFILES]
    assert len(jobs)==32
    if selected:
        jobs=[j for j in jobs if j["model"] in selected]
    checked={}
    for j in jobs:
        checked[j["id"]] = verify_job(j)
        print(j["id"],checked[j["id"]]["passed"],flush=True)
    for model in {j["model"] for j in jobs}:
        full,accum = [checked[f"D02-{model}--{e}--fp32"] for e in PROFILES]
        for x,y in zip(full["steps"],accum["steps"],strict=True):
            assert x["batch_sha256"]==y["batch_sha256"] and x["reference_sha256"]==y["reference_sha256"]
    failed=[k for k,r in checked.items() if not r["passed"]]
    count=len(jobs)
    rows=[s for r in checked.values() for s in r["steps"]]
    return dict(scope="D02 CPU profiles. Tolerance verdict applies to pre-clip gradients only. No D03 recovery verdict.",
                profiles=count,updates=count*8,comparisons=count*5,padded=count,failed=failed,
                gradient_coordinates=sum(s["results"]["gradient"]["elements"] for s in rows),
                max_relative_l2=max(s["results"]["gradient"]["relative_l2"] for s in rows),
                outside_elements=sum(s["results"]["gradient"]["outside"] for s in rows),jobs=checked)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models",nargs="+")
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    report=audit(args.models)
    args.out.write_bytes((json.dumps(report,indent=2,allow_nan=False)+"\n").encode())
    print({k:v for k,v in report.items() if k!="jobs"})
