"""Evaluate registered B02 noise predictions and run B03/B05 sampler jobs on a saved CPU model."""
import argparse
import json
from pathlib import Path
import time

import numpy as np
from PIL import Image
import torch

from b_materials import classify
from b_oracle import contact, evaluate as evaluate_points, predict as oracle_noise
from b_train import LAB, MATERIAL, Training, file_hash, job_table, read, tensor_hash, write


def frozen(name):
    row=next(r for r in read(MATERIAL/"report.json")["files"] if r["name"]==name)
    path=MATERIAL/name
    if file_hash(path)!=row["sha256"]:
        raise ValueError("Frozen material differs: "+name)
    return path


def sample_mse(prediction, target):
    return ((prediction.double()-target.double()).square().flatten(1).mean(1)).numpy()


@torch.inference_mode()
def denoise(run,job,out):
    arrays={}
    rows=[]
    task=job["task"]
    task_index=int(task[1:])
    centers=np.asarray(run.design["B1"]["centers"],dtype=np.float64)
    for split in job["splits"]:
        clean=torch.from_numpy(np.load(frozen(task.lower()+"-"+split+".npy"),allow_pickle=False)).float()
        for t in job["times"]:
            key=split+"_"+str(t)
            seed=task_index*100000+{"dev":20000,"test":30000}[split]+t
            generator=np.random.Generator(np.random.PCG64(seed))
            eps=torch.from_numpy(generator.standard_normal(tuple(clean.shape)).astype(np.float32))
            k=torch.full((len(clean),),t-1,dtype=torch.long)
            noisy=run.noisy(clean,k,eps)
            metrics={"zero":sample_mse(torch.zeros_like(eps),eps)}
            if task=="B1":
                reference=torch.from_numpy(oracle_noise(noisy.numpy().astype(np.float64),float(run.abar[t-1]),centers))
                metrics["oracle"]=sample_mse(reference,eps)
            for label,net in (("raw",run.model),("EMA",run.ema)):
                values=torch.cat([net(noisy[i:i+64],k[i:i+64]) for i in range(0,len(k),64)])
                metrics[label]=sample_mse(values,eps)
                if task=="B1":
                    metrics[label+"_to_oracle"]=sample_mse(values,reference)
            for name,values in metrics.items():
                assert len(values)==len(clean) and np.isfinite(values).all()
                arrays[key+"_"+name]=values
            rows.append(dict(split=split,t=t,seed=seed,slots=len(clean),noise_sha256=tensor_hash(eps),
                             noisy_sha256=tensor_hash(noisy),mean={name:float(v.mean()) for name,v in metrics.items()}))
    np.savez_compressed(out/"per-example.npz",**arrays)
    means={s:{k:float(np.mean([r["mean"][k] for r in rows if r["split"]==s])) for k in rows[0]["mean"]} for s in job["splits"]}
    return dict(rows=rows,grid_means=means,per_example_sha256=file_hash(out/"per-example.npz"))


def stripe_metrics(images,run):
    spec=run.spec
    rows=[json.loads(line) for line in frozen("b2-train-rows.jsonl").read_bytes().splitlines()]
    train=run.data.numpy()
    indices=[np.asarray([r["row"] for r in rows if r["mode"]==mode]) for mode in range(30)]
    masks=np.stack([train[idx[0],0]>0 for idx in indices])
    finite=np.isfinite(images).reshape(len(images),-1).all(axis=1)
    assignment=np.full(len(images),30,dtype=np.int64)
    best=np.full(len(images),-1,dtype=np.int64)
    nearest=np.full(len(images),-1,dtype=np.int64)
    amplitude,error,margin,nearest_rmse=(np.full(len(images),np.nan) for _ in range(4))
    valid=np.zeros(len(images),dtype=bool)
    if finite.any():
        x=images[finite].astype(np.float64)
        result=classify(x,masks)
        best[finite]=result["mode"]
        amplitude[finite],error[finite],margin[finite]=result["amplitude"],result["rmse"],result["margin"]
        valid[finite]=result["valid"]
        assignment[valid]=best[valid]
        # In each geometry only foreground brightness varies. The nearest allowed
        # brightness is the one closest to this output's foreground mean.
        flat=x.reshape(len(x),256)
        dists=np.empty((len(x),30))
        chosen=np.empty((len(x),30),dtype=np.int64)
        for mode,idx in enumerate(indices):
            mask=masks[mode].ravel()
            levels=np.asarray([rows[j]["amplitude"] for j in idx])
            mean=flat[:,mask].mean(axis=1)
            selected=idx[np.abs(mean[:,None]-levels).argmin(axis=1)]
            chosen[:,mode]=selected
            dists[:,mode]=np.square(flat-train[selected].reshape(-1,256)).mean(axis=1)
        win=dists.argmin(axis=1)
        nearest[finite]=chosen[np.arange(len(x)),win]
        nearest_rmse[finite]=np.sqrt(dists.min(axis=1))
    counts=np.bincount(assignment,minlength=31)
    target=np.array([1/30]*30+[0.])
    reference=np.sort([r["amplitude"] for r in rows])
    ecdf=None
    by_mode=[]
    if valid.any():
        generated=np.sort(amplitude[valid])
        grid=np.union1d(reference,generated)
        ecdf=max(float(np.max(np.abs(np.searchsorted(reference,grid,side=side)/len(reference)
                                      -np.searchsorted(generated,grid,side=side)/len(generated)))) for side in ("left","right"))
    for i in range(30):
        vals=amplitude[assignment==i]
        by_mode.append(dict(n=len(vals),mean=float(vals.mean()) if len(vals) else None))
    stats=dict(slots=len(images),finite=int(finite.sum()),valid=float(valid.mean()),coverage=int((counts[:30]>0).sum()),
               tv=float(.5*np.abs(counts/len(images)-target).sum()),mode_counts_and_invalid=counts.tolist(),
               horizontal=int(counts[:15].sum()),vertical=int(counts[15:30].sum()),brightness_ecdf=ecdf,brightness_by_mode=by_mode)
    threshold=spec["quality_thresholds"]
    stats["meets_sampling_thresholds"]=bool(stats["valid"]>=threshold["validity_min"] and stats["coverage"]==threshold["coverage"]
        and stats["tv"]<=threshold["tv_max"] and ecdf is not None and ecdf<=threshold["ecdf_max"])
    return stats,dict(assignment=assignment,best_template=best,amplitude=amplitude,rmse=error,margin=margin,finite=finite,
                      nearest_train_row=nearest,nearest_train_rmse=nearest_rmse)


def summarize(points,run):
    if run.task=="B2":
        return stripe_metrics(points,run)
    centers=np.asarray(run.spec["centers"],dtype=float)
    stats,labels,distance,finite=evaluate_points(points,centers,run.spec["radius"])
    thresholds=run.spec["quality_thresholds"]
    lo,hi=thresholds["mode_mean_axis_variance_interval"]
    shapes=all(m["n"]>=thresholds["min_valid_per_mode"] and
               np.linalg.norm(np.asarray(m["mean"])-c)<=thresholds["mode_mean_distance_max"] and
               lo<=np.trace(m["covariance"])/2<=hi for c,m in zip(centers,stats["modes"],strict=True))
    stats["meets_sampling_thresholds"]=bool(stats["valid"]>=thresholds["validity_min"] and stats["coverage"]==8
                                           and stats["tv"]<=thresholds["tv_max"] and shapes)
    return stats,dict(assignment=labels,distance=distance,finite=finite)


def draw(shape,seed):
    return torch.randn(shape,dtype=torch.float32,generator=torch.Generator(device="cpu").manual_seed(seed))


def contact_stripes(images,path):
    canvas=np.full((8*18,8*18),192,dtype=np.uint8)
    for i,x in enumerate(images[:64,0]):
        row,col=divmod(i,8)
        tile=np.rint((np.clip(x,-1,1)+1)*127.5).astype(np.uint8) if np.isfinite(x).all() else np.zeros((16,16),dtype=np.uint8)
        canvas[row*18:row*18+16,col*18:col*18+16]=tile
    Image.fromarray(canvas).resize((432,432),Image.Resampling.NEAREST).save(path)


@torch.inference_mode()
def sample(run,job,out,limit):
    start=time.monotonic()
    schedule=read(MATERIAL/"schedule.json")
    beta=torch.tensor(schedule["beta"],dtype=torch.float32)
    abar=torch.tensor(schedule["abar_including_clean"],dtype=torch.float32)
    steps=schedule["times"][job["sampler"]]["descending_with_clean_endpoint"]
    assert len(steps)-1==job["nfe_per_sample"]
    n=job["sample_count"]
    shape=(n,*run.data.shape[1:])
    base=int(run.task[1:])*10000000+job["sampling_seed"]
    x=draw(shape,base)
    initial=tensor_hash(x)
    model=run.model if job["group"]=="B05" else run.ema
    failed=torch.zeros(n,dtype=torch.bool)
    step_trace=[]
    keep={min(steps,key=lambda s:abs(s-v)) for v in (64,128,192,256)}
    arrays={"path_256":x[:64].numpy().copy()}
    for t,u in zip(steps,steps[1:]):
        a,b=abar[t],abar[u]
        z=draw(shape,base+100000+t) if job["sampler"]=="ddpm256" and t>1 else None
        for i in range(0,n,run.design["sample_batch"]):
            sub=x[i:i+run.design["sample_batch"]]
            k=torch.full((len(sub),),t-1,dtype=torch.long)
            eps=model(sub,k)
            clean=(sub-(1-a).sqrt()*eps)/a.sqrt()
            failed[i:i+len(sub)] |= ~torch.isfinite(clean.flatten(1)).all(1)
            if run.spec["clip_x0"]:
                clean=clean.clamp(-1,1)
            if u==0:
                sub.copy_(clean)
            elif z is not None:
                variance=beta[t-1]*(1-b)/(1-a)
                sub.copy_(b.sqrt()*beta[t-1]/(1-a)*clean+(1-beta[t-1]).sqrt()*(1-b)/(1-a)*sub+variance.sqrt()*z[i:i+len(sub)])
            else:
                aligned=(sub-a.sqrt()*clean)/(1-a).sqrt()
                sub.copy_(b.sqrt()*clean+(1-b).sqrt()*aligned)
        failed |= ~torch.isfinite(x.flatten(1)).all(1)
        x[failed]=float("nan")
        if u in keep:
            arrays["path_"+str(u)]=x[:64].numpy().copy()
        step_trace.append(dict(t=t,next_t=u,nonfinite=int(failed.sum()),z_sha256=tensor_hash(z) if z is not None else None))
        if time.monotonic()-start>limit:
            np.save(out/"interrupted.npy",x.numpy(),allow_pickle=False)
            write(out/"interrupted.json",dict(completed_time=u,slots=n,trace=step_trace))
            raise TimeoutError("Reverse chain interrupted after a whole time step")
    points=x.numpy()
    stats,slot_data=summarize(points,run)
    np.savez_compressed(out/"samples.npz",x0=points,**arrays,**slot_data)
    if run.task=="B1":
        contact(points,np.asarray(run.spec["centers"]),out/"first-64.png")
    else:
        contact_stripes(points,out/"first-64.png")
    return dict(statistics=stats,steps=step_trace,initial_sha256=initial,output_sha256=tensor_hash(x),
                samples_sha256=file_hash(out/"samples.npz"),nfe_per_slot=len(steps)-1)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--task",choices=("B1","B2"),required=True)
    p.add_argument("--seed",type=int,choices=(101,202,303),required=True)
    p.add_argument("--groups",nargs="+",choices=("B02","B03","B05"),required=True)
    p.add_argument("--train",type=Path,required=True,help="Directory of completed B01 job folders")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--wall-seconds",type=float,default=3600,help="Per sampling job")
    a=p.parse_args()
    if not a.wall_seconds>0:p.error("Positive time limit required")
    jobs=job_table()
    selected=[j for j in jobs.values() if j["group"] in a.groups and j["task"]==a.task and j.get("training_seed")==a.seed]
    if set(j["group"] for j in selected)!=set(a.groups):p.error("Selected groups do not all exist for this training seed")
    parent=jobs[f"B01-{a.task}-{a.seed}"]
    run=Training(parent)
    folder=a.train/parent["id"]
    report=read(folder/"report.json")
    assert report["job"]==parent["id"] and report["binding"]==run.identity and report["status"]=="complete"
    print(len(selected),"jobs;",sum(j.get("sample_count",0) for j in selected),"sampling slots",flush=True)
    for j in selected:
        begin=time.monotonic()
        step=0 if j["group"]=="B05" else parent["optimizer_updates"]
        checkpoint=folder/f"step-{step:04d}.pt"
        checksum=file_hash(checkpoint)
        assert checksum==report["checkpoints"][checkpoint.name]
        run.restore(checkpoint)
        assert run.completed==step
        dest=a.out/j["id"]
        dest.mkdir(parents=True,exist_ok=False)
        write(dest/"plan.json",dict(job=j,checkpoint=checkpoint.name,sha256=checksum))
        values=denoise(run,j,dest) if j["group"]=="B02" else sample(run,j,dest,a.wall_seconds)
        write(dest/"report.json",dict(job=j,binding=run.identity,source_sha256=file_hash(Path(__file__)),
                                     checkpoint_sha256=checksum,seconds=time.monotonic()-begin,**values))
        print(j["id"],round(time.monotonic()-begin,2),flush=True)


if __name__=="__main__":
    main()
