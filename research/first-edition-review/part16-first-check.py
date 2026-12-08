"""Verify saved row scores, nearest templates, latent moments and checkpoint identities."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
import torch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LAB=ROOT/"labs/109-latent-image-generation"
sys.path.insert(0,str(LAB))
from b_first_train import MATERIAL, digest, read, setup
from b_models import FirstStage, seeded


def verify_training(folder,route,seed,state):
    report=read(folder/"report.json")
    trace=folder/"trace.jsonl"
    assert digest(trace)==report["trace_sha256"] and report["status"]=="complete"
    streams={}
    for name in ("indices","posterior"):
        text=f"Lab109/v1|stream|{route}|{seed}|{name}".encode()
        start=int.from_bytes(hashlib.sha256(text).digest()[:8],"big") % (2**63)
        streams[name]=torch.Generator().manual_seed(start)
    histogram=np.zeros(64,dtype=np.int64)
    steps=trace.read_bytes().splitlines()
    assert len(steps)==3000
    for number,line in enumerate(steps,1):
        row=json.loads(line)
        assert row["step"]==number and np.isfinite(row["loss"]) and np.isfinite(row["preclip_norm"])
        idx=torch.randint(216,(24,),generator=streams["indices"])
        assert hashlib.sha256(idx.numpy().tobytes()).hexdigest()==row["indices"]
        if route=="KL":
            noise=torch.randn((24,4,8,8),generator=streams["posterior"])
            assert hashlib.sha256(noise.numpy().tobytes()).hexdigest()==row["posterior"]
        else:
            assert row["posterior"] is None
        if route=="VQ":
            counts=np.array(row["code_counts"])
            assert counts.shape==(64,) and counts.sum()==1536 and np.all(counts>=0)
            histogram+=counts
    assert all(torch.equal(gen.get_state(),state["streams"][name]) for name,gen in streams.items())
    if route=="VQ":
        assert histogram.tolist()==report["vq_usage"] and np.array_equal(histogram,state["vq_usage"].numpy())


def check(record, route, seed):
    evaluation=record/"evaluation"
    ar=evaluation/f"AR-{route}-{seed}"
    cache=evaluation/f"X-{route}-{seed}"
    source=record/"train"/f"AT-{route}-{seed}"
    checkpoint=source/"step-3000.pt"
    h=digest(checkpoint)
    report=read(ar/"report.json")
    exported=read(cache/"report.json")
    assert h==report["checkpoint_sha256"]==exported["checkpoint_sha256"]==read(source/"report.json")["checkpoints"][checkpoint.name]
    state=torch.load(checkpoint,map_location="cpu",weights_only=True)
    assert state["completed"]==3000 and state["seed"]==seed
    verify_training(source,route,seed,state)
    net=FirstStage(route).eval()
    net.load_state_dict(state["raw"],strict=True)
    del state
    mats=np.load(MATERIAL/"evaluation-library.npy").reshape(-1,3072).astype(np.float64)/255
    ref=[json.loads(s) for s in (MATERIAL/"evaluation-library.jsonl").read_bytes().splitlines()]
    norm=(mats*mats).sum(axis=1)
    radius=read(MATERIAL/"scorer-contract.json")["acceptance_radius"]
    checked=0
    for split,variants in report["result"].items():
        rgb=np.load(MATERIAL/(split+".npy"));x=torch.from_numpy(rgb).permute(0,3,1,2).contiguous().float()/127.5-1
        records=[json.loads(s) for s in (MATERIAL/(split+".jsonl")).read_bytes().splitlines()]
        for variant,summary in variants.items():
            file=ar/(split+"-"+variant+".npz")
            assert digest(file)==summary["arrays_sha256"]
            with np.load(file) as a:
                out=a["reconstruction"];noise=a["posterior_noise"] if route=="KL" else None
                if noise is not None:
                    expected=torch.zeros((len(x),4,8,8)) if variant=="mode" else torch.randn((len(x),4,8,8),generator=seeded("recon",seed,split,int(variant[4:])))
                    assert np.array_equal(expected.numpy(),noise)
                with torch.inference_mode():
                    regenerated=net(x[:32],None if noise is None else torch.from_numpy(noise[:32]))[0].numpy()
                assert np.array_equal(regenerated,out[:32])
                px=out.transpose(0,2,3,1).astype(np.float64)*.5+.5
            saved=read(ar/(split+"-"+variant+".json"));counts={k:0 for k in summary["counts"]}
            for start in range(0,len(x),24):
                group=px[start:start+24].reshape(-1,3072)
                squared=((group*group).sum(axis=1)[:,None]+norm[None,:]-2*group@mats.T)/3072
                order=np.argsort(squared,axis=1,kind="stable")
                for j,idxs in enumerate(order):
                    i=start+j;r=saved[i];orig=records[i];best,second=idxs[:2]
                    distances=np.sqrt(np.maximum(squared[j,[best,second]],0))
                    accepted=distances[0]<=radius and distances[1]-distances[0]>1e-12
                    nearest=ref[best]
                    assert r["id"]==orig["id"] and r["nearest"]==nearest["id"] and r["accepted"]==bool(accepted)
                    assert np.allclose(distances,[r["rmse"],r["runner_up"]],atol=2e-10,rtol=0)
                    flags={k:bool(accepted and nearest[k+"_index"]==orig[k+"_index"]) for k in ("color","shape","position")}
                    flags.update(condition=all(flags.values()),accepted=bool(accepted),detail=bool(accepted and nearest["detail_dx"]==orig["detail_dx"]))
                    for key,val in flags.items():
                        assert val==r[key];counts[key]+=val
                    cx,cy=orig["center_xy"];y,col=np.ogrid[:32,:32]
                    detail=(col==cx+orig["detail_dx"]) & (np.abs(y-cy)<=2)
                    fg=(np.maximum(abs(y-cy),abs(col-cx))<=orig["radius"]) if orig["shape_index"]==0 else ((y-cy)**2+(col-cx)**2<=orig["radius"]**2)
                    e=(px[i]-rgb[i].astype(np.float64)/255)**2
                    for key,val in (("all",e.mean()),("foreground",e[fg].mean()),("detail",e[detail].mean()),("background",e[~fg].mean())):
                        assert abs(r["mse"][key]-val)<1e-12
                    checked+=1
            assert counts==summary["counts"] and summary["rows"]==len(x)
        if route=="KL":
            draws=[read(ar/f"{split}-draw{j}.json") for j in range(4)]
            means=read(ar/(split+"-posterior-mean-errors.json"))
            for i,row in enumerate(means):
                assert row["finite"]==4 and all(abs(row["mse"][k]-sum(d[i]["mse"][k] for d in draws)/4)<1e-12 for k in row["mse"])
    stats=exported["result"]
    rows=read(cache/"rows.json")
    assert len(rows)==stats["rows"]==216 and digest(cache/"latents.npz")==stats["arrays_sha256"]
    train=np.load(MATERIAL/"train.npy")
    for i,row in enumerate(rows):
        assert row["row"]==i and row["pixel_sha256"]==hashlib.sha256(train[i].tobytes()).hexdigest()
    with np.load(cache/"latents.npz") as a:
        key="mean" if route=="KL" else "encoded"
        data=torch.from_numpy(train).permute(0,3,1,2).contiguous().float()/127.5-1
        with torch.inference_mode():
            for first in range(0,len(train),32):
                actual=net.encoder(data[first:first+32]).numpy()
                if route=="KL":
                    actual,lv=np.split(actual,2,axis=1)
                    assert np.array_equal(np.clip(lv,-12,4),a["logvar"][first:first+32])
                assert np.array_equal(actual,a[key][first:first+32])
        z=a[key].astype(np.float64)
        posterior_variance=float(np.exp(a["logvar"].astype(np.float64)).mean()) if route=="KL" else 0.
        var=float(np.var(z))+posterior_variance
        assert abs(var-stats["variance"])<max(1,var)*1e-12 and np.float32(1/math.sqrt(var))==stats["runtime_scale"]
        abar=math.exp(math.fsum(math.log1p(-(.0001+.0999*i/255)) for i in range(256)))
        second=(float((z**2).mean())+posterior_variance)*stats["runtime_scale"]**2
        bound=.5*256*(abar*second-abar-math.log1p(-abar))
        assert abs(bound-stats["terminal_expected_kl"])<1e-12 and (bound<=.01)==stats["terminal_passed"]
        for n,p in net.named_parameters():assert hashlib.sha256(p.detach().numpy().tobytes()).hexdigest()==stats["weights_sha256"][n]
        if route=="VQ":
            code=net.codebook.weight.detach().numpy().astype(np.float64)
            choices=np.square(z.transpose(0,2,3,1)[:,:,:,None,:]-code).sum(-1).argmin(-1)
            assert np.array_equal(a["indices"],choices)
    return dict(route=route,seed=seed,checked_reconstructions=checked,training_cache_rows=len(rows),
                fixed_checkpoint=h,nearest_comparison="float64 squared norms and matrix product",
                region_masks="original center, radius, shape and five-pixel line",native_forward_rows_per_view=32)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",type=Path,default=HERE/"part16-first-stage")
    p.add_argument("--seed",type=int,choices=(101,202,303),default=101)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    setup(a.seed)
    result=[check(a.record,route,a.seed) for route in ("AE","KL","VQ")]
    a.out.write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(sum(r["checked_reconstructions"] for r in result))
