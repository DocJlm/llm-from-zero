"""Run selected B04 jobs from the frozen eight-mode population distribution on CPU."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import time

import numpy as np
from PIL import Image, ImageDraw
import torch

from b_materials import oracle

LAB=Path(__file__).resolve().parent
MATERIAL=LAB/"results/b-materials-first-v1"


def read(path):
    return json.loads(path.read_bytes())


def save(path,value):
    path.write_bytes((json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def noise(n,seed):
    generator=torch.Generator(device="cpu").manual_seed(seed)
    return torch.randn(n,2,dtype=torch.float32,generator=generator).numpy()


def predict(x,a,centers):
    variance=a*np.float32(0.01)+(1-a)
    residual=x[:,None,:]-np.sqrt(a)*centers[None,:,:]
    scores=-(residual**2).sum(axis=2)/(2*variance)
    weights=np.exp(scores-scores.max(axis=1,keepdims=True))
    weights/=weights.sum(axis=1,keepdims=True)
    return (np.sqrt(1-a)/variance)*(x-np.sqrt(a)*(weights@centers))


def evaluate(points, centers, radius):
    x=points.astype(np.float64)
    finite=np.isfinite(x).all(axis=1)
    labels=np.full(len(x),len(centers),dtype=np.int64)
    distance=np.full(len(x),np.inf)
    d=np.linalg.norm(x[finite,None,:]-centers[None,:,:],axis=2)
    best=d.argmin(axis=1)
    distance[finite]=d.min(axis=1)
    labels[finite]=np.where(distance[finite]<=radius,best,len(centers))
    counts=np.bincount(labels,minlength=9)
    modes=[]
    for i,n in enumerate(counts[:8]):
        selected=x[labels==i]
        modes.append(dict(n=int(n),mean=selected.mean(axis=0).tolist() if n else None,
                          covariance=np.cov(selected.T,ddof=1).tolist() if n>1 else None))
    stats=dict(slots=len(x),finite=int(finite.sum()),mode_counts_and_invalid=counts.tolist(),modes=modes,
               valid=float((labels<8).mean()),coverage=int((counts[:8]>0).sum()),
               tv=float(.5*np.abs(counts/len(x)-np.array([.125]*8+[0.])).sum()),
               finite_mean=x[finite].mean(axis=0).tolist() if finite.any() else None,
               finite_covariance=np.cov(x[finite].T,ddof=1).tolist() if finite.sum()>1 else None)
    return stats,labels,distance,finite


def contact(points,centers,out):
    size=52
    image=Image.new("RGB",(8*size,8*size),"white")
    draw=ImageDraw.Draw(image)
    for i,p in enumerate(points[:64]):
        left,top=(i%8)*size,(i//8)*size
        draw.rectangle((left,top,left+size-1,top+size-1),outline="#cccccc")
        def xy(v):
            return left+size/2+v[0]*15,top+size/2-v[1]*15
        for c in centers:
            x,y=xy(c)
            draw.point((x,y),fill="#777777")
        if np.isfinite(p).all() and np.abs(p).max()<1.58:
            x,y=xy(p)
            draw.ellipse((x-2,y-2,x+2,y+2),fill="#135d92")
        else:
            draw.text((left+2,top+1),"out",fill="#a33030")
    image.save(out)


def run(job,out,limit):
    start=time.perf_counter()
    design=read(LAB/"b-design-v1.json")
    saved=read(MATERIAL/"report.json")
    assert saved["passed"]
    identities={row["name"]:row["sha256"] for row in saved["files"]}
    for name in ("b-design-v1.json","b-plan-v1.json","schedule.json","b1-test.npy"):
        assert sha((MATERIAL/name).read_bytes())==identities[name],name
    for name in ("b-design-v1.json","b-plan-v1.json"):
        assert (LAB/name).read_bytes()==(MATERIAL/name).read_bytes()
    schedule=read(MATERIAL/"schedule.json")
    beta=np.array(schedule["beta"],dtype=np.float32)
    abar=np.array(schedule["abar_including_clean"],dtype=np.float32)
    steps=schedule["times"][job["sampler"]]["descending_with_clean_endpoint"]
    n=job["sample_count"]
    assert n==2048 and len(steps)-1==job["nfe_per_sample"] and steps[-1]==0 and steps[0]==256
    base=10000000+job["sampling_seed"]
    x=noise(n,base)
    centers=np.array(design["B1"]["centers"],dtype=np.float32)
    keep={min(steps,key=lambda t:abs(t-target)) for target in (0,64,128,192,256)}
    batch=design["sample_batch"]
    assert batch==64
    arr={"x256":x.copy()}
    rng_trace=[]
    for t,next_t in zip(steps,steps[1:]):
        a,b=abar[t],abar[next_t]
        z=noise(n,base+100000+t) if job["sampler"]=="ddpm256" and t>1 else None
        if z is not None:rng_trace.append(dict(t=t,sha256=sha(z.tobytes())))
        for i in range(0,n,batch):
            v=x[i:i+batch]
            eps=predict(v,a,centers)
            if i==0:
                independent,_=oracle(v[0].astype(np.float64),float(a),centers.astype(np.float64))
                assert np.allclose(eps[0],independent,rtol=1e-4,atol=8e-5)
            x0=(v-np.sqrt(1-a)*eps)/np.sqrt(a)
            if next_t==0:
                v[:]=x0
            elif z is not None:
                posterior=beta[t-1]*(1-b)/(1-a)
                v[:]=np.sqrt(b)*beta[t-1]/(1-a)*x0+np.sqrt(1-beta[t-1])*(1-b)/(1-a)*v+np.sqrt(posterior)*z[i:i+batch]
            else:
                aligned=(v-np.sqrt(a)*x0)/np.sqrt(1-a)
                v[:]=np.sqrt(b)*x0+np.sqrt(1-b)*aligned
        if next_t in keep:arr["x"+str(next_t)]=x.copy()
        if time.perf_counter()-start>limit:
            np.save(out/"interrupted-points.npy",x,allow_pickle=False)
            save(out/"interrupted.json",dict(after_time=next_t,elapsed=time.perf_counter()-start,slots=n))
            raise TimeoutError("Wall limit at a completed reverse step: "+str(next_t))
    assert x.dtype==np.float32
    stats,labels,distance,finite=evaluate(x,centers.astype(np.float64),design["B1"]["radius"])
    thresholds=design["B1"]["quality_thresholds"]
    lo,hi=thresholds["mode_mean_axis_variance_interval"]
    for center,mode in zip(centers,stats["modes"],strict=True):
        mode["within_shape_thresholds"]=bool(mode["n"]>=thresholds["min_valid_per_mode"]
            and np.linalg.norm(np.array(mode["mean"])-center)<=thresholds["mode_mean_distance_max"]
            and lo<=np.trace(mode["covariance"])/2<=hi)
    stats["meets_sampling_thresholds"]=bool(stats["valid"]>=thresholds["validity_min"] and
        stats["coverage"]==thresholds["coverage"] and stats["tv"]<=thresholds["tv_max"] and
        all(m["within_shape_thresholds"] for m in stats["modes"]))
    arr.update(assignment=labels,distance=distance,finite=finite)
    np.savez_compressed(out/"samples.npz",**arr)
    contact(x,centers,out/"first-64.png")
    test=np.load(MATERIAL/"b1-test.npy",allow_pickle=False)
    reference=evaluate(test,centers.astype(np.float64),design["B1"]["radius"])[0]
    save(out/"report.json",dict(id=job["id"],job=job,steps=steps,statistics=stats,test_reference=reference,
         seed_base=base,initial_sha256=sha(arr["x256"].tobytes()),step_noise=rng_trace,output_sha256=sha(x.tobytes()),
         sample_arrays_sha256=sha((out/"samples.npz").read_bytes()),selected_times=sorted(keep),
         seconds=time.perf_counter()-start,source_sha256=sha(Path(__file__).read_bytes()),
         materials={k:identities[k] for k in ("b-design-v1.json","b-plan-v1.json","schedule.json","b1-test.npy")},
         python=platform.python_version(),torch=str(torch.__version__),numpy=np.__version__,
         device="CPU FP32, one Torch thread; float64 metric accumulation",training_updates=0))
    print(job["id"],stats["valid"],stats["coverage"],stats["tv"],flush=True)



if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs",nargs="+",required=True,help="One or more B04 job IDs, or all-b04")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--wall-seconds",type=float,default=600,help="Per-job limit")
    args=p.parse_args()
    jobs=[j for j in read(LAB/"b-plan-v1.json")["jobs"] if j["group"]=="B04"]
    if args.jobs!=["all-b04"]:
        by_id={j["id"]:j for j in jobs}
        if len(set(args.jobs))!=len(args.jobs) or any(k not in by_id for k in args.jobs):p.error("Unknown or duplicate B04 ID")
        jobs=[by_id[k] for k in args.jobs]
    if not args.wall_seconds>0:p.error("Use a positive wall limit")
    print(len(jobs),"jobs;",sum(j["sample_count"] for j in jobs),"slots;",sum(j["sample_count"]*j["nfe_per_sample"] for j in jobs),"analytic predictions",flush=True)
    args.out.mkdir(parents=True,exist_ok=False)
    torch.set_num_threads(1)
    for job in jobs:
        dest=args.out/job["id"];dest.mkdir()
        run(job,dest,args.wall_seconds)
