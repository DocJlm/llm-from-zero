"""Independently check Lab108 B state, per-example denominators, sample classifications and display values."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import sys

import numpy as np
import torch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LAB=ROOT/"labs/108-image-diffusion"
sys.path.insert(0,str(LAB))
from b_materials import oracle
from b_resume_probe import same_tree
from b_train import MATERIAL, Training, file_hash, job_table, read, tensor_hash


def verify_gates(task,record):
    run=read(record/"checks"/("B00-"+task)/"report.json")
    resume=record/"checks"/("B06-"+task)
    gate=read(resume/"report.json")
    control=read(resume/"adam-control.json")
    assert gate["passed"] and run["passed"]
    assert sum(int(np.prod(row["shape"])) for row in run["gradients"])==run["parameters"]
    assert all(np.isfinite(row["norm"]) for row in run["gradients"])
    def steps(path):
        return [json.loads(line) for line in path.read_bytes().splitlines()]
    continuous=steps(resume/"continuous/trace.jsonl")
    assert continuous==steps(resume/"prefix/trace.jsonl")+steps(resume/"resumed/trace.jsonl")
    assert continuous[7]==control["correct"] and continuous[7]["raw_sha256"]!=control["reset_adam"]["raw_sha256"]
    assert all(continuous[7][k]==control["reset_adam"][k] for k in control["matching_fields"])
    end=[torch.load(resume/name/"step-0020.pt",map_location="cpu",weights_only=True) for name in ("continuous","resumed")]
    assert same_tree(*end) and len(continuous)==20
    return dict(parameters=run["parameters"],tensors=len(run["gradients"]),matched_steps=len(continuous),
                step8_loss=continuous[7]["loss"],reset_adam_difference=control["max_raw_parameter_difference"])


def verify_grid(folder,training,parent):
    r=read(folder/"report.json")
    step=parent["optimizer_updates"]
    ckpt=training/f"step-{step:04d}.pt"
    assert file_hash(ckpt)==r["checkpoint_sha256"]
    session=Training(parent)
    session.restore(ckpt)
    assert session.completed==step
    points=session.task=="B1"
    controls={}
    with np.load(folder/"per-example.npz",allow_pickle=False) as data, torch.no_grad():
        for row in r["rows"]:
            split,t=row["split"],row["t"]
            key=split+"_"+str(t)+"_"
            raw=np.load(MATERIAL/(session.task.lower()+"-"+split+".npy"),allow_pickle=False)
            shape=raw.shape
            seed=int(session.task[1:])*100000+{"dev":20000,"test":30000}[split]+t
            eps=np.random.Generator(np.random.PCG64(seed)).standard_normal(shape).astype(np.float32)
            assert hashlib.sha256(eps.tobytes()).hexdigest()==row["noise_sha256"]
            for kind,m in row["mean"].items():
                a=data[key+kind]
                assert a.shape==(row["slots"],) and len(a)==len(raw)
                assert np.isclose(a.sum(dtype=np.float64)/len(a),m,rtol=0,atol=1e-14)
            np.testing.assert_allclose(data[key+"zero"],np.mean(eps.astype(float).reshape(len(eps),-1)**2,axis=1),
                                       rtol=2e-15,atol=2e-15)
            # A fresh forward on one original 64-row batch, with separately regenerated noise.
            clean=torch.from_numpy(raw[:64]).float()
            target=torch.from_numpy(eps[:64])
            a=session.abar[t-1]
            noisy=a.sqrt()*clean+(1-a).sqrt()*target
            k=torch.full((len(clean),),t-1,dtype=torch.long)
            scalar_mse_difference=0.0
            if points:
                centers=np.asarray(session.spec["centers"],dtype=float)
                scalar=np.stack([oracle(point,float(a),centers)[0] for point in noisy.numpy().astype(float)])
                error=np.mean((scalar-eps[:64])**2,axis=1)
                scalar_mse_difference=float(np.abs(error-data[key+"oracle"][:64]).max())
            for name,net in (("raw",session.model),("EMA",session.ema)):
                pred=net(noisy,k)
                expected=(pred.double()-target.double()).square().flatten(1).mean(1).numpy()
                np.testing.assert_allclose(expected,data[key+name][:64],rtol=1e-10,atol=2e-12)
                if points:
                    error=np.mean((pred.numpy()-scalar)**2,axis=1)
                    scalar_mse_difference=max(scalar_mse_difference,float(np.abs(error-data[key+name+"_to_oracle"][:64]).max()))
            # The material sampler uses a float32 within-component variance. Here
            # the independent per-point oracle computes that coefficient in float64.
            if points and scalar_mse_difference>=1e-5:
                raise ValueError(f"Scalar oracle MSE discrepancy at {key}: {scalar_mse_difference}")
            controls.setdefault(split,[]).append(dict(time=t,**row["mean"]))
            if points:
                controls[split][-1]["scalar_oracle_max_abs_mse_difference"]=scalar_mse_difference
    for split,rows in controls.items():
        assert [x["time"] for x in rows]==session.design["evaluation_times"]
        for kind,m in r["grid_means"][split].items():
            assert abs(statistics.mean(x[kind] for x in rows)-m)<1e-13
    return dict(grid=controls,mean=r["grid_means"])


def classify_stripes(x,data,train,rows):
    # Expand squared distances to all 30 affine templates independently.
    flat=x.astype(np.float64).reshape(len(x),256)
    finite=np.isfinite(flat).all(1)
    observed=flat[finite]
    mask=np.zeros((30,16,16),dtype=bool)
    for i in range(15):
        mask[i,i:i+2,:]=True
        mask[i+15,:,i:i+2]=True
    mask=mask.reshape(30,256)
    amp=observed@mask.T/32
    energy=np.square(observed+1).sum(1)[:,None]
    mse=(energy-32*(amp+1)**2)/256
    order=np.argsort(mse,axis=1,kind="stable")
    n=np.arange(len(observed))
    best=order[:,0]
    error=np.sqrt(np.maximum(0,mse[n,best]))
    gap=np.sqrt(np.maximum(0,mse[n,order[:,1]]))-error
    brightness=amp[n,best]
    valid=(error<=.10)&(brightness>=.45)&(brightness<=1.05)&(gap>=.02)
    labels=np.full(len(x),30,dtype=int)
    labels[finite]=np.where(valid,best,30)
    np.testing.assert_allclose(data["rmse"][finite],error,rtol=1e-8,atol=3e-8)
    np.testing.assert_allclose(data["margin"][finite],gap,rtol=1e-8,atol=3e-8)
    # Several templates can tie on a constant invalid image; only a valid label must be unique.
    np.testing.assert_array_equal(labels,data["assignment"])
    for i in (0,71,len(x)-1):
        if not finite[i]:continue
        dist=np.mean((flat[i]-train.reshape(-1,256))**2,axis=1)
        j=data["nearest_train_row"][i]
        assert abs(dist[j]-dist.min())<1e-12 and abs(data["nearest_train_rmse"][i]**2-dist.min())<1e-12
    values=brightness[valid]
    levels=np.asarray([r["amplitude"] for r in rows])
    if len(values):
        thresholds=np.unique(np.r_[values,levels])
        ks=max(max(abs((values<=v).mean()-(levels<=v).mean()),abs((values<v).mean()-(levels<v).mean())) for v in thresholds)
    else:ks=None
    return labels,ks


def build(record,tasks):
    plan=job_table()
    built={}
    samples=[]
    initial_hashes={}
    z_hashes={}
    main_updates=0
    for task in tasks:
        gates=verify_gates(task,record)
        seeds={}
        for seed in (101,202,303):
            parent=plan[f"B01-{task}-{seed}"]
            train=record/"train"/parent["id"]
            info=read(train/"report.json")
            assert info["status"]=="complete" and info["completed"]==parent["optimizer_updates"]
            main_updates+=info["completed"]
            assert info["trace_sha256"]==file_hash(train/"trace.jsonl")
            for n,h in info["checkpoints"].items():
                assert file_hash(train/n)==h
            trace=[json.loads(line) for line in (train/"trace.jsonl").read_bytes().splitlines()]
            assert [r["step"] for r in trace]==list(range(1,info["completed"]+1))
            denoise=verify_grid(record/"outcomes"/f"B02-{task}-{seed}",train,parent)
            seeds[str(seed)]=dict(updates=info["completed"],**denoise,
                training_loss_100=[statistics.mean(row["loss"] for row in trace[i:i+100]) for i in range(0,len(trace),100)])
        built[task]=dict(gate=gates,seeds=seeds)
    if "B2" in tasks:
        original=np.load(MATERIAL/"b2-train.npy",allow_pickle=False).astype(float)
        train_rows=[json.loads(s) for s in (MATERIAL/"b2-train-rows.jsonl").read_bytes().splitlines()]
    real_slots=0
    for j in plan.values():
        if j["group"] not in ("B03","B05") or j["task"] not in tasks:continue
        folder=record/"outcomes"/j["id"]
        r=read(folder/"report.json")
        assert r["job"]==j and r["samples_sha256"]==file_hash(folder/"samples.npz")
        assert len(r["steps"])==j["nfe_per_sample"] and r["steps"][-1]["next_t"]==0
        task=j["task"]
        sampling=j["sampling_seed"]
        initial_hashes.setdefault((task,sampling),set()).add(r["initial_sha256"])
        z=[v["z_sha256"] for v in r["steps"] if v["z_sha256"]]
        if j["sampler"]=="ddpm256":
            assert len(z)==255 and r["steps"][-1]["z_sha256"] is None
            z_hashes.setdefault((task,sampling),set()).add(tuple(z))
        else:assert not z
        s=r["statistics"]
        with np.load(folder/"samples.npz",allow_pickle=False) as d:
            x=d["x0"]
            assert len(x)==j["sample_count"]==s["slots"] and hashlib.sha256(x.tobytes()).hexdigest()==r["output_sha256"]
            finite=np.isfinite(x.reshape(len(x),-1)).all(1)
            assert int(finite.sum())==s["finite"] and np.array_equal(finite,d["finite"])
            if task=="B1":
                centers=np.asarray(read(LAB/"b-design-v1.json")[task]["centers"])
                dist=np.linalg.norm(x.astype(float)[:,None,:]-centers[None,:,:],axis=2)
                labels=np.where(finite & (dist.min(1)<=.35),dist.argmin(1),8)
                ref=read(HERE/"part16-diffusion-oracle"/f"B04-B1-{j['sampler']}-{sampling}"/"report.json")
                assert ref["initial_sha256"]==r["initial_sha256"]
                assert [step["sha256"] for step in ref["step_noise"]]==z
            else:
                labels,ks=classify_stripes(x,d,original,train_rows)
                assert (ks==s["brightness_ecdf"] if ks is None else abs(ks-s["brightness_ecdf"])<1e-12)
            np.testing.assert_array_equal(labels,d["assignment"])
        modes={"B1":8,"B2":30}[task]
        hist=np.bincount(labels,minlength=modes+1)
        tv=sum(abs(n/len(x)-q) for n,q in zip(hist,[1/modes]*modes+[0],strict=True))*.5
        assert hist.tolist()==s["mode_counts_and_invalid"] and abs(tv-s["tv"])<1e-12
        assert s["coverage"]==int((hist[:-1]>0).sum()) and abs(s["valid"]-(1-hist[-1]/len(x)))<1e-12
        samples.append(dict(id=j["id"],task=task,model="initial" if j["group"]=="B05" else str(j["training_seed"]),
                            sampler=j["sampler"],seed=sampling,total=len(x),valid=len(x)-int(hist[-1]),coverage=s["coverage"],
                            tv=s["tv"],ecdf=s.get("brightness_ecdf"),thresholds=s["meets_sampling_thresholds"]))
        real_slots+=len(x)
    assert len(samples)==19*len(tasks) and all(len(x)==1 for x in list(initial_hashes.values())+list(z_hashes.values()))
    summaries=[]
    for task in built:
        for model, values in built[task]["seeds"].items():
            scores=values["mean"]["test"]
            values["joint_thresholds"]={}
            for sampler in ("ddpm256","ddim64","ddim16"):
                pair=[r for r in samples if (r["task"],r["model"],r["sampler"])==(task,model,sampler)]
                assert sorted(r["seed"] for r in pair)==[11,22]
                values["joint_thresholds"][sampler]=scores["EMA"]<scores["zero"] and all(r["thresholds"] for r in pair)
        for sampler in ("ddpm256","ddim64","ddim16"):
            for seed in (11,22):
                rows=[v for v in samples if (v["task"],v["sampler"],v["seed"])==(task,sampler,seed) and v["model"]!="initial"]
                assert len(rows)==3
                rates=[v["valid"]/v["total"] for v in rows]
                summaries.append(dict(task=task,sampler=sampler,sampling_seed=seed,training_seeds=[int(v["model"]) for v in rows],
                    valid_fraction_mean=statistics.mean(rates),valid_fraction_sample_sd=statistics.stdev(rates),
                    tv_mean=statistics.mean(x["tv"] for x in rows),tv_sample_sd=statistics.stdev(x["tv"] for x in rows)))
    assert real_slots==sum(j.get("sample_count",0) for j in plan.values() if j["group"] in {"B03","B05"} and j["task"] in tasks)
    return dict(tasks=built,samples=samples,by_training_seed=summaries,model_sample_slots=real_slots,
                main_updates=main_updates,diagnostic_updates=40*len(tasks),additional_adam_control_updates=2*len(tasks))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",type=Path,default=HERE/"part16-denoising-record")
    p.add_argument("--out",type=Path)
    p.add_argument("--task",choices=("B1","B2"),help="Check one self-contained reader package")
    args=p.parse_args()
    tasks=(args.task,) if args.task else ("B1","B2")
    lesson=build(args.record,tasks)
    if args.out:
        args.out.write_bytes((json.dumps(lesson,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode())
    else:
        baseline=read(args.record/"lesson.json")
        assert lesson["tasks"]=={t:baseline["tasks"][t] for t in tasks}
        for k in ("samples","by_training_seed"):
            assert lesson[k]==[r for r in baseline[k] if r["task"] in tasks]
        if not args.task:
            assert lesson==baseline
    print(lesson["main_updates"],len(lesson["samples"]),lesson["model_sample_slots"])
