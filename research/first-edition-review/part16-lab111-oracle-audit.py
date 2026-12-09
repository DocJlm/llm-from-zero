"""Independent ODE and metric replay from material fields, with all committed slots retained."""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LAB=ROOT/"labs/111-flow-matching"
BASE=HERE/"part16-lab111"
DATA=BASE/"oracle-v1"
MAT=LAB/"results/materials-first-v1"
sys.path.insert(0,str(LAB))
import b_materials as pop


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check_dir(p,job):
    assert read(p/"plan.json")==job and read(p/"result.json")["status"]=="completed"
    assert read(p/"COMMITTED.json")==dict(id=job["id"],manifest=digest(p/"manifest.json"))
    index=read(p/"manifest.json")
    assert set(index)=={f.name for f in p.iterdir()}-{"manifest.json","COMMITTED.json"}
    for n,r in index.items():
        path=p/n
        assert digest(path)==r["sha256"] and path.stat().st_size==r["bytes"]
        if n.endswith(".npy"):
            a=np.load(path,allow_pickle=False)
            assert list(a.shape)==r["shape"] and str(a.dtype)==r["dtype"] and np.isfinite(a).all()
    limits=read(p/"limits.json")
    for line in (p/"rank0.jsonl").read_bytes().splitlines():
        item=json.loads(line)
        assert item["seconds"]<limits["seconds"] and item["free_bytes"]>=limits["disk_bytes"]
        assert item["process_peak_bytes"]<=limits["ram_bytes"]
    return digest(p/"COMMITTED.json")


def replay(job,dist,x,steps):
    # Different batch shape and the original unsimplified posterior, including the quadratic.
    a,b=(0.,1.) if job["interval"]=="full" else (.02,.98)
    def v(t,z):
        return pop.oracle(dist,z,t,job["path"])["velocity"]
    for i in range(steps):
        t=a if not i else a+(b-a)*i/steps
        end=b if i+1==steps else a+(b-a)*(i+1)/steps
        h=end-t
        k1=v(t,x)
        if job["method"]=="euler":
            x=x+h*k1
        elif job["method"]=="midpoint":
            x=x+h*v((end+t)/2,x+k1*(h/2))
        else:
            assert job["method"]=="rk4_3_8"
            k2=v((2*t+end)/3,x+k1*(h/3))
            k3=v((t+2*end)/3,x+(k2-k1/3)*h)
            k4=v(end,x+(k1-k2+k3)*h)
            x=x+((k1+k4)+3*(k2+k3))*(h/8)
    return x


def kernel(x,y,same):
    # Recount with 256 rows at a time, subtract self-kernels analytically.
    total=0.
    for block in np.array_split(x,len(x)//256):
        d=(block[:,None,0]-y[None,:,0])**2+(block[:,None,1]-y[None,:,1])**2
        total+=sum(float(np.exp(c*d).sum()) for c in (-50.,-2.,-.5,-.125))/4
    return (total-len(x)*same)/(len(x)*(len(y)-same))


def population(x,y,dist,region):
    n=len(x)
    alpha,sigma=(1.,0.) if region=="full" else (.98,1.-.98)
    comps=[]
    second=np.zeros((2,2))
    mu=np.zeros(2)
    for w,m,s in zip(dist["weights"],dist["means"],dist["stds"],strict=True):
        center=alpha*np.array(m)
        var=(alpha*np.array(s))**2+sigma**2
        mu+=w*center
        second+=w*(np.diag(var)+np.outer(center,center))
        comps.append(math.log(w/(2*math.pi*math.sqrt(var.prod())))-.5*((x-center)**2/var).sum(axis=1))
    logs=np.stack(comps)
    norm=np.logaddexp.reduce(logs,axis=0)
    mass=np.exp(logs-norm).mean(axis=1)
    sq=[]
    for j in range(64):
        angle=math.pi*j/64
        def proj(z):
            return np.sort(z[:,0]*math.cos(angle)+z[:,1]*math.sin(angle),kind="mergesort")
        sq.append(float(np.mean((proj(x)-proj(y))**2)))
    out=dict(mean_l2=float(np.linalg.norm(mu-x.mean(axis=0))),
             raw_second_frobenius=float(np.linalg.norm(second-(x[:,:,None]*x[:,None,:]).mean(axis=0))),
             target_nll=float(-norm.mean()),sliced_w2_squared=math.fsum(sq)/64,
             mmd2_unbiased=kernel(x,x,1)+kernel(y,y,1)-2*kernel(x,y,0))
    if dist["id"]=="M8":
        out["responsibility_tv"]=float(np.abs(mass-dist["weights"]).sum()/2)
    return out,sq,mass


def compare(saved, fresh, tolerance):
    delta=float(np.max(np.abs(np.asarray(saved)-fresh)))
    assert delta<=tolerance,(delta,tolerance)
    return delta


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    bindings=read(LAB/"d-bindings-v1.json")["combined_dependencies"]
    plan=read(LAB/"b-plan-v1.json")["jobs"]
    dp={j["id"]:j for j in read(LAB/"d-plan-v1.json")["jobs"]}
    dist={d["id"]:d for d in read(LAB/"b-inputs-v1.json")["distributions"]}
    commits={}
    for name,slug in (("D:env/B/cpu-full","environment"),("D:inputs/cpu-full","inputs")):
        p=BASE/"cpu-v1"/slug
        commits[name]=check_dir(p,dp[name])
        cpu=read(p/"identity.json")["cpu"]
        assert all(digest(ROOT/q)==h for q,h in cpu["sources"].items())
    approved=[j for j in plan if j["kind"].startswith("oracle_")]
    rows={}
    for job in approved:
        name=job["id"]
        key="B:"+name
        folder=DATA/name.replace("/","--")
        mark=check_dir(folder,job)
        identity=read(folder/"identity.json")
        assert identity["base"]["cpu"]==cpu
        assert all(digest(LAB/q)==h for q,h in identity["base"]["sources"].items())
        assert identity["dependencies"]=={d:commits[d] for d in bindings[key]}
        commits[key]=mark
        ref=job["kind"]=="oracle_reference"
        result=read(folder/"result.json")
        assert result["network_calls"]==result["optimizer_updates"]==0
        events=[json.loads(line) for line in (folder/"rank0.jsonl").read_bytes().splitlines()]
        dataset=job["dataset"]
        d=dist[dataset]
        row=dict(commit=mark,analytic_calls=0,analytic_samples=0,splits={})
        for part,n in (("dev",1024),("test",4096)):
            proof=result["splits"][part]
            assert proof["passed"]
            def array(name,parent=folder):
                return np.load(parent/(part+"-"+name+".npy"),allow_pickle=False)
            slots=read(folder/"slots.json")[part]
            assert slots["ids"]==[f"{dataset}:sample-{part}:505:{i:06}" for i in range(n)]
            noise,data,_=pop.draw(d,"sample-"+part,505,range(n))
            full=job["interval"]=="full"
            path=MAT/dataset/f"sample-{part}-{'noise' if full else 'bridge_start'}.npy"
            x=noise if full else .02*data+.98*noise
            assert slots["source_sha256"]==digest(path) and np.array_equal(x,np.load(path,allow_pickle=False))
            stages=[("coarse",128),("fine",256)] if ref else [("points",job["steps"])]
            deltas={}
            for stage,num in stages:
                per=num*{"euler":1,"midpoint":2,"rk4_3_8":4}[job["method"]]
                records=[e for e in events if e["stage"]==stage and e["split"]==part]
                assert [(e["first"],e["stop"],e["cumulative_stage_calls"]) for e in records]==[
                    (i,i+64,(1+i//64)*per) for i in range(0,n,64)]
                calls=records[-1]["cumulative_stage_calls"]
                row["analytic_calls"]+=calls
                row["analytic_samples"]+=calls*64
                deltas[stage]=compare(array(stage),replay(job,d,x,num),1e-8)
            if ref:
                y=array("fine")
                error=np.linalg.norm(array("coarse")-y,axis=1)
                rel=error/(1+np.linalg.norm(y,axis=1))
                compare(array("coarse-fine"),np.column_stack((error,rel)),1e-14)
                assert float(rel.max())==proof["coarse_vs_fine"]["maximum"]<=.001
                if dataset=="G":
                    mu=np.array([1.25,-.75])
                    var=np.array([.36,1.21])
                    truth=mu+np.sqrt(var)*x if full else .98*mu+np.sqrt((.98**2*var+.02**2)/(.02**2*var+.98**2))*(x-.02*mu)
                    compare(array("exact"),truth,1e-14)
                    assert (np.linalg.norm(y-truth,axis=1)/(1+np.linalg.norm(truth,axis=1))).max()<=1e-4
                else:
                    assert proof["exact"] is None
            else:
                assert identity["metrics_sha256"]==digest(LAB/"b_metrics.py")
                target=DATA/job["dependencies"][0].replace("/","--")
                assert read(target/"slots.json")[part]==slots
                y=array("fine",target)
                output=array("points")
                diff=np.linalg.norm(output-y,axis=1)
                rel=diff/(1+np.linalg.norm(y,axis=1))
                compare(array("solver"),np.column_stack((diff,rel)),1e-14)
                assert array("finite").all() and len(array("finite"))==n
                for col,vals in (("absolute",diff),("relative",rel)):
                    assert proof[col]==dict(mean=float(vals.mean()),maximum=float(vals.max()),worst_slot=int(vals.argmax()))
                src,tgt,_=pop.draw(d,"reference-"+part,606,range(n))
                other=tgt if full else .98*tgt+.02*src
                assert np.array_equal(array("independent"),other)
                actual,sq,mass=population(output,other,d,job["interval"])
                saved=proof["population"]
                assert saved["produced"]==saved["planned"]==saved["finite"]==n
                assert saved["missing"]==saved["nonfinite"]==0
                deltas["metrics"]=max(compare(saved[k],v,1e-10) for k,v in actual.items())
                compare(saved["squared_by_direction"],sq,1e-11)
                if dataset=="M8":
                    compare(saved["masses"],mass,1e-12)
            row["splits"][part]=dict(slots=n,max_absolute_differences=deltas)
        for k in ("analytic_samples","analytic_calls"):
            assert row[k]==result[k]==job["planned_"+k]
        rows[name]=row
        print(name,flush=True)
    assert len(rows)==66
    total=dict(scope="Full FP64 field replay, original Gaussian-mixture oracle, separate reduction and independent sample reconstruction. No learned model.",
               planned_B=len(plan),recorded_B=len(rows),planned_D=len(dp),recorded_D=2,reference_jobs=6,
               sample_jobs=60,scored_slots=60*5120,analytic_calls=sum(r["analytic_calls"] for r in rows.values()),
               analytic_samples=sum(r["analytic_samples"] for r in rows.values()),training_updates=0,
               audit_tolerance=dict(endpoints=1e-8,metrics=1e-10),audit_source=digest(Path(__file__)),
               jobs=rows)
    (HERE/"part16-lab111-oracle-audit.json").write_bytes((json.dumps(total,indent=2,allow_nan=False)+"\n").encode())
    print({k:v for k,v in total.items() if k!="jobs"})


if __name__=="__main__":
    main()
