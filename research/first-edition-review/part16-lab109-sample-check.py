"""Recompute reference slot identities, DDIM probes, decoder outputs and the full template histogram."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / "labs/109-latent-image-generation"
sys.path.insert(0,str(LAB))
from b_first_train import MATERIAL, digest, job_table, read, setup, tensor_sha
from b_models import Denoiser, FirstStage


def starts(route, seed):
    stage = "PIX" if route=="PIX" else "LAT"
    raw = hashlib.sha256(f"Lab109/v1|sample|{stage}|{seed}".encode()).digest()
    generator = torch.Generator().manual_seed(int.from_bytes(raw[:8],"big")%(2**63))
    shape = (3,32,32) if route=="PIX" else (4,8,8)
    return torch.randn((3072,*shape), generator=generator)


def model_for(job, record):
    control = job["group"]=="Z"
    folder = record / "train" / f"DT-{job['route']}-{job['seed']}"
    step = 0 if control else 6000
    p = folder / f"step-{step:04d}.pt"
    assert digest(p)==read(folder/"report.json")["checkpoints"][p.name]
    state=torch.load(p,map_location="cpu",weights_only=True)
    net=Denoiser(3 if job["route"]=="PIX" else 4).eval()
    net.load_state_dict(state["raw" if control else "ema"])
    return net


def check_path(job, record, folder, initial):
    net = model_for(job,record)
    ticks = sorted(1+int(i*255//(job["steps"]-1)) for i in range(job["steps"]))
    ts = list(reversed(ticks))+[0]
    a = [torch.tensor(math.prod(1-(.0001+.0999*k/255) for k in range(t)),dtype=torch.float32) for t in ts]
    assert ts==read(folder/"plan.json")["times"]
    batch = initial[:32]
    original = torch.zeros((32,3),dtype=torch.int64)
    null = torch.ones(32,dtype=torch.bool)
    with np.load(folder/"c0s0p0/trajectory.npz") as tr:
        for j,t in enumerate(ts[:-1]):
            assert np.array_equal(batch[0].numpy(),tr["input"][j])
            k=torch.full((32,),t-1)
            if job["cfg_scale"]==1:
                eps = given = net(batch,k,original,~null)
            else:
                # Keep the registered stacked forward shape when checking bitwise reproducibility.
                merged = net(batch.repeat(2,1,1,1),k.repeat(2),original.repeat(2,1),torch.cat((null,~null)))
                empty,given=merged[:32],merged[32:]
                assert np.array_equal(empty[0].numpy(),tr["null"][j])
                eps=empty+job["cfg_scale"]*(given-empty)
            assert np.array_equal(given[0].numpy(),tr["given"][j]) and np.array_equal(eps[0].numpy(),tr["guided"][j])
            x0=(batch-torch.sqrt(1-a[j])*eps)/torch.sqrt(a[j])
            if job["route"]=="PIX":
                x0=torch.clip(x0,-1,1)
                eps=(batch-torch.sqrt(a[j])*x0)/torch.sqrt(1-a[j])
            assert np.array_equal(x0[0].numpy(),tr["x0"][j]) and np.array_equal(eps[0].numpy(),tr["effective"][j])
            batch=torch.sqrt(a[j+1])*x0+torch.sqrt(1-a[j+1])*eps
            if j+1==len(ticks)//2:
                assert np.array_equal(batch.numpy(),tr["midpoint_batch"])
                batch=torch.from_numpy(tr["midpoint_batch"].copy())
    with np.load(folder/"c0s0p0/outputs.npz") as out:
        assert np.array_equal(batch.numpy(),out["image" if job["route"]=="PIX" else "terminal_latent"][:32])
    return len(ticks)


def template_rows(images, table, ref_norm, radius, refs, rows, condition_id):
    normalized=images.transpose(0,2,3,1).astype(np.float64)*.5+.5
    flat=normalized.reshape(len(images),-1)
    bounded=(np.isfinite(flat).all(axis=1)&(flat>=0).all(axis=1)&(flat<=1).all(axis=1))
    ids=np.flatnonzero(bounded)
    usable=flat[ids]
    squared=(np.square(usable).sum(axis=1)[:,None]+ref_norm[None,:]-2*usable@table.T)/3072
    distances=np.sqrt(np.maximum(squared,0))
    ranked=np.argsort(distances,axis=1,kind="stable")
    hits=np.zeros(16,dtype=np.int64)
    accepted=0
    for i in np.flatnonzero(~bounded):
        r=rows[i]
        assert not r["bounded"] and not r["accepted"] and not r["matched"] and r["nearest"] is None
        assert r["finite"]==bool(np.isfinite(flat[i]).all())
    for k,i in enumerate(ids):
        r=rows[i]
        first,second=ranked[k,:2]
        d1,d2=distances[k,[first,second]]
        if d2-d1<1e-9:
            # Symmetric templates can have equal distance. Use direct squared differences to order the tied group.
            candidates=np.flatnonzero(distances[k]<=d2+1e-9)
            direct=np.sqrt(np.square(table[candidates]-usable[k]).mean(axis=1))
            ranked_direct=np.argsort(direct,kind="stable")[:2]
            first,second=candidates[ranked_direct]
            d1,d2=direct[ranked_direct]
        tied=bool(d2-d1<=1e-12)
        accept=not tied and d1<=radius
        matched=bool(accept and refs[first]["condition_id"]==condition_id)
        assert (r["completed"] and r["finite"] and r["bounded"] and r["nearest"]==refs[first]["id"] and
                r["variant"]==refs[first]["variant"] and r["matched"]==matched and r["accepted"]==accept and r["tied"]==tied)
        assert np.allclose([d1,d2],[r["distance"],r["runner_up"]],atol=2e-10,rtol=0)
        accepted+=int(accept)
        if matched:
            hits[refs[first]["variant"]]+=1
    return hits,accepted


@torch.inference_mode()
def verify(job, record, first_stage, root):
    folder=root/job["id"]
    plan,report=read(folder/"plan.json"),read(folder/"report.json")
    assert plan["job"]==job and report["status"]=="complete" and report["plan_sha256"]==digest(folder/"plan.json")
    start=starts(job["route"],job["sampling_seed"])
    assert tensor_sha(start)==plan["initial_sha256"]
    steps=check_path(job,record,folder,start)
    dec=None
    if job["route"]!="PIX":
        dec=FirstStage(job["route"]).eval()
        weight=first_stage/"train"/f"AT-{job['route']}-{job['seed']}"/"step-3000.pt"
        assert digest(weight)==plan["models"]["first_stage_sha256"]
        dec.load_state_dict(torch.load(weight,weights_only=True,map_location="cpu")["raw"])
    table=np.load(MATERIAL/"evaluation-library.npy").reshape(-1,3072).astype(np.float64)/255
    ref_norm=np.square(table).sum(axis=1)
    refs=[json.loads(line) for line in (MATERIAL/"evaluation-library.jsonl").read_bytes().splitlines()]
    radius=read(MATERIAL/"scorer-contract.json")["acceptance_radius"]
    total=accepted=matched=0
    passed=[]
    for group in range(24):
        cid=f"c{group//8}s{group//4%2}p{group%4}"
        shard=folder/cid
        rc=read(shard/"receipt.json")
        assert digest(shard/"receipt.json")==report["shards"][cid]["receipt_sha256"]
        assert tensor_sha(start[group*128:(group+1)*128])==rc["initial_sha256"]
        assert all(digest(shard/name)==h for name,h in rc["files"].items())
        rows=[json.loads(line) for line in (shard/"slots.jsonl").read_bytes().splitlines()]
        assert len(rows)==128 and all(r["slot"]==group*128+j and r["requested"]==cid for j,r in enumerate(rows))
        with np.load(shard/"outputs.npz") as raw:
            images=raw["image"]
            assert images.shape==(128,3,32,32) and images.dtype==np.float32
            if dec is not None:
                z=torch.from_numpy(raw["terminal_latent"])/plan["models"]["scale"]
                if job["route"]=="VQ":
                    # Distances in float64 give a separate nearest-code check for each of the 64 grid positions.
                    codebook=dec.codebook.weight.detach().numpy().astype(np.float64)
                    tokens=z.permute(0,2,3,1).numpy().astype(np.float64)
                    d=np.square(tokens[:,:,:,None,:]-codebook).sum(axis=-1)
                    ids=raw["codes"]
                    # FP32 rounds some nearly equal distances differently. Verify the stored choice against the
                    # original dtype and measure its distance against the double-precision minimum.
                    direct=(z.permute(0,2,3,1).unsqueeze(-2)-dec.codebook.weight).square().sum(-1).argmin(-1)
                    assert np.array_equal(ids,direct.numpy())
                    best=np.take_along_axis(d,ids[:,:,:,None],axis=-1)[...,0]
                    assert np.allclose(best,d.min(-1),rtol=5e-7,atol=1e-12)
                    z=dec.codebook(direct).permute(0,3,1,2)
                rebuilt=torch.cat([dec.decoder(x) for x in z.split(32)]).numpy()
                assert np.array_equal(rebuilt,images)
            hist,n=template_rows(images,table,ref_norm,radius,refs,rows,cid)
        targets=[r["variant"] for r in refs if r["condition_id"]==cid and r["split"] in ("train","combination_holdout")]
        support=hist[targets].tolist()
        bins=np.array([*support,128-sum(support)])/128
        tv=.5*np.abs(bins-np.array([1/len(targets)]*len(targets)+[0])).sum()
        c=report["condition_results"][group]
        assert c["condition"]==cid and c["support"]==targets and c["counts"]==support and c["other"]==128-sum(support)
        assert c["coverage"]==sum(v>0 for v in support) and c["legal_coverage"]==np.count_nonzero(hist)
        assert abs(c["tv"]-tv)<1e-12 and c["accepted"]==n and c["matched"]==hist.sum()
        ok=hist.sum()/128>=(.8 if len(targets)==12 else .5) and c["coverage"]>=(10 if len(targets)==12 else 8) and tv<=(.25 if len(targets)==12 else .40)
        assert c["passed"]==bool(ok)
        passed.append(bool(ok))
        accepted+=n
        matched+=int(hist.sum())
        total+=len(rows)
    assert total==report["completed"]==report["planned"]==3072 and accepted==report["accepted"] and matched==report["matched"]
    assert report["passed_all_conditions"]==all(passed) and report["unfinished_slots"]==[]
    return dict(job=job["id"],slots=total,matched=matched,accepted=accepted,passed_conditions=sum(passed),
                first_batch_replayed_steps=steps,midpoint_reloaded=True,decoder_images_checked=total if dec is not None else 0,
                source=digest(Path(__file__)),report_sha256=digest(folder/"report.json"))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job",required=True)
    parser.add_argument("--samples",type=Path,required=True)
    parser.add_argument("--diffusion",type=Path,required=True)
    parser.add_argument("--first-stage",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    a=parser.parse_args()
    job=job_table()[a.job]
    setup(job["seed"])
    proof=verify(job,a.diffusion,a.first_stage,a.samples)
    a.out.parent.mkdir(exist_ok=True,parents=True)
    a.out.write_bytes((json.dumps(proof,indent=2)+"\n").encode())
    print(proof,flush=True)
