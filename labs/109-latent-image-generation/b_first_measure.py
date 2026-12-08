"""Reconstruct every registered first-stage input and export the training-only latent cache."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import platform
import time
from dataclasses import dataclass

import numpy as np
import torch

from b_first_train import LAB, MATERIAL, ROUTES, digest, job_table, read, save_json, setup
from b_materials import classify
from b_models import FirstStage, seeded


@dataclass
class Evaluation:
    route: str
    seed: int
    model: FirstStage
    design: dict
    images: torch.Tensor


def rows(file):
    return [json.loads(line) for line in file.read_bytes().splitlines()]


def score(predictions, original, origins, library, templates, radius):
    result = []
    background = np.array([16,16,16],dtype=np.uint8)
    detail_color = np.array([240,240,240],dtype=np.uint8)
    for prediction, image, origin in zip(predictions, original, origins, strict=True):
        predicted = prediction.transpose(1,2,0).astype(np.float64)/2+.5
        actual = image.astype(np.float64)/255
        region = np.any(image != background,axis=-1)
        detail = np.all(image == detail_color,axis=-1)
        assert detail.sum()==5
        error = (predicted-actual)**2
        finite = bool(np.isfinite(predicted).all())
        bounded = finite and bool((predicted >= 0).all() and (predicted <= 1).all())
        reason = None if bounded else ("outside_range" if finite else "nonfinite")
        found = classify(predicted, library, radius) if bounded else dict(
            nearest=None, accepted=False, distance=None, runner_up=None, tied=False)
        target = templates[found["nearest"]] if bounded else {}
        accepted = found["accepted"]
        correct = {key:bool(accepted and target[key+"_index"]==origin[key+"_index"]) for key in ("color","shape","position")}
        record = dict(id=origin["id"],nearest=target.get("id"),accepted=accepted,invalid_input=reason,
                      rmse=found["distance"],runner_up=found["runner_up"],tied=found["tied"],
                      **correct,condition=all(correct.values()),
                      detail=bool(accepted and target["detail_dx"]==origin["detail_dx"]),
                      mse=dict(all=float(error.mean()),foreground=float(error[region].mean()),
                               detail=float(error[detail].mean()),background=float(error[~region].mean())) if finite else None)
        result.append(record)
    return result


@torch.inference_mode()
def reconstruction(run, dest):
    library = np.load(MATERIAL/"evaluation-library.npy",allow_pickle=False).astype(np.float64)/255
    templates = rows(MATERIAL/"evaluation-library.jsonl")
    radius = read(MATERIAL/"scorer-contract.json")["acceptance_radius"]
    splits = {}
    run.model.eval()
    for split in run.design["evaluation"]["reconstruction_splits"]:
        original = np.load(MATERIAL/(split+".npy"),allow_pickle=False)
        origins = rows(MATERIAL/(split+".jsonl"))
        x = torch.from_numpy(original).permute(0,3,1,2).contiguous().float()/127.5-1
        variants = ["mode"] + (["draw"+str(i) for i in range(4)] if run.route=="KL" else [])
        splits[split] = {}
        draws = []
        for variant in variants:
            if run.route == "KL":
                noise = torch.zeros((len(x),4,8,8)) if variant=="mode" else torch.randn(
                    (len(x),4,8,8),generator=seeded("recon",run.seed,split,int(variant[4:])))
            else:
                noise = None
            output = []
            for start in range(0,len(x),32):
                image = run.model(x[start:start+32],None if noise is None else noise[start:start+32])[0]
                output.append(image.numpy())
            output = np.concatenate(output)
            values = score(output,original,origins,library,templates,radius)
            if variant != "mode":
                draws.append(values)
            filename = split+"-"+variant+".npz"
            arrays = {"reconstruction":output}
            if noise is not None:
                arrays["posterior_noise"] = noise.numpy()
            np.savez_compressed(dest/filename,**arrays)
            save_json(dest/(split+"-"+variant+".json"),values)
            valid_mse = [r["mse"] for r in values if r["mse"] is not None]
            mse = {k:float(np.mean([r[k] for r in valid_mse])) if valid_mse else None
                   for k in ("all","foreground","detail","background")}
            background_mse = float(np.mean((original.astype(np.float64)/255-16/255)**2))
            counts = {k:sum(r[k] for r in values) for k in ("accepted","condition","color","shape","position","detail")}
            splits[split][variant] = dict(rows=len(values),counts=counts,mse=mse,finite_rows=len(valid_mse),
                missing_mse=len(values)-len(valid_mse),all_background_mse=background_mse,
                thresholds=(counts["accepted"]/len(values)>=.9 and counts["condition"]/len(values)>=.9
                            and counts["detail"]/len(values)>=.9 and len(valid_mse)==len(values) and mse["all"]<background_mse),
                arrays_sha256=digest(dest/filename))
        if draws:
            per_image = []
            for four in zip(*draws, strict=True):
                assert len({r["id"] for r in four}) == 1
                valid = [r["mse"] for r in four if r["mse"] is not None]
                means = {k:sum(v[k] for v in valid)/len(valid) for k in valid[0]} if valid else None
                per_image.append(dict(id=four[0]["id"],planned=len(four),finite=len(valid),mse=means,
                                      accepted=sum(r["accepted"] for r in four)))
            save_json(dest/(split+"-posterior-mean-errors.json"),per_image)
    return splits


@torch.inference_mode()
def export_cache(run, dest):
    run.model.eval().requires_grad_(False)
    values = []
    for start in range(0,len(run.images),32):
        values.append(run.model.encoder(run.images[start:start+32]).numpy())
    encoded = np.concatenate(values)
    arrays = {}
    if run.route == "KL":
        mean, logvar = np.split(encoded,2,axis=1)
        logvar = np.clip(logvar,-12,4)
        arrays.update(mean=mean,logvar=logvar)
        u = mean.astype(np.float64)
        variance = np.exp(logvar.astype(np.float64))
    else:
        u = encoded.astype(np.float64)
        variance = np.zeros_like(u)
        arrays["encoded"] = encoded
        if run.route=="VQ":
            codes = run.model.codebook.weight.detach().numpy()
            distances = ((encoded.transpose(0,2,3,1)[:,:,:,None,:]-codes)**2).sum(axis=-1)
            arrays["indices"] = distances.argmin(-1).astype(np.uint8)
    mean = float(u.mean())
    second = float((u*u+variance).mean())
    pooled_variance = second-mean*mean
    if not np.isfinite(pooled_variance) or pooled_variance<=1e-12:
        raise ValueError("Degenerate latent variance")
    scale = 1/math.sqrt(pooled_variance)
    scale32 = np.float32(scale)
    abar = np.cumprod(1-np.linspace(.0001,.1,256,dtype=np.float64))[-1]
    norm2 = float((u*u+variance).sum(axis=(1,2,3)).mean())*float(scale32)**2
    terminal_kl = .5*(abar*norm2+256*(-abar-math.log1p(-abar)))
    np.savez_compressed(dest/"latents.npz",**arrays)
    source = rows(MATERIAL/"train.jsonl")
    save_json(dest/"rows.json",[dict(row=i,id=r["id"],pixel_sha256=r["pixel_sha256"]) for i,r in enumerate(source)])
    weights = {name:hashlib.sha256(p.detach().contiguous().numpy().tobytes()).hexdigest()
               for name,p in run.model.named_parameters()}
    quantization = None
    if run.route == "VQ":
        indices = arrays["indices"]
        counts = np.bincount(indices.flatten(), minlength=64)
        proportions = counts[counts>0]/indices.size
        entropy = float(-np.sum(proportions*np.log(proportions)))
        chosen = codes[indices].transpose(0,3,1,2).astype(np.float64)
        quantization = dict(counts=counts.tolist(),unused=int((counts==0).sum()),entropy_nats=entropy,
                            effective_codes=math.exp(entropy),mse=float(np.mean((chosen-u)**2)))
    return dict(rows=len(u),weights_sha256=weights,quantization=quantization,
                mean=mean,second_moment=second,variance=pooled_variance,scale=scale,
                runtime_scale=float(scale32),channel_mean=u.mean(axis=(0,2,3)).tolist(),
                channel_variance=((u*u+variance).mean(axis=(0,2,3))-u.mean(axis=(0,2,3))**2).tolist(),
                terminal_abar=float(abar),terminal_expected_kl=float(terminal_kl),terminal_passed=bool(terminal_kl<=.01),
                arrays_sha256=digest(dest/"latents.npz"),rows_sha256=digest(dest/"rows.json"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--route",required=True,choices=ROUTES)
    p.add_argument("--seed",type=int,required=True,choices=(101,202,303))
    for flag in ("train","out"):
        p.add_argument("--"+flag,type=Path,required=True)
    p.add_argument("--groups",choices=("AR","X"),nargs="+",required=True)
    a = p.parse_args()
    setup(a.seed)
    job = job_table()[f"AT-{a.route}-{a.seed}"]
    folder = a.train/job["id"]
    prior = read(folder/"report.json")
    if prior["job"]!=job["id"] or prior["status"]!="complete" or prior["completed"]!=job["optimizer_updates"]:
        raise ValueError("Complete the registered first-stage training job")
    checkpoint = folder/"step-3000.pt"
    if digest(checkpoint)!=prior["checkpoints"].get(checkpoint.name):
        raise ValueError("Final checkpoint digest mismatch")
    state = torch.load(checkpoint,map_location="cpu",weights_only=True)
    if (state["job"],state["seed"],state["completed"],state["binding"])!=(job["id"],a.seed,3000,prior["binding"]):
        raise ValueError("Final checkpoint belongs to another run")
    binding = state["binding"]
    for name in ("b_models.py","b-design-v1.json","b-plan-v1.json"):
        assert digest(LAB/name)==binding["sources"][name]
    assert digest(MATERIAL/"report.json")==binding["material_report_sha256"]
    model = FirstStage(a.route).eval()
    model.load_state_dict(state["raw"],strict=True)
    del state
    artifacts = read(MATERIAL/"report.json")["artifacts"]
    for item in artifacts:
        path = MATERIAL/Path(item["path"]).name
        if path.suffix in {".npy",".jsonl"} or path.name=="scorer-contract.json":
            assert digest(path)==item["sha256"],path.name
    images = torch.from_numpy(np.load(MATERIAL/"train.npy",allow_pickle=False)).permute(0,3,1,2).contiguous().float()/127.5-1
    run = Evaluation(a.route,a.seed,model,read(LAB/"b-design-v1.json"),images)
    for group in a.groups:
        name = f"{group}-{a.route}-{a.seed}"
        dest = a.out/name
        dest.mkdir(parents=True,exist_ok=False)
        start = time.monotonic()
        try:
            result = reconstruction(run,dest) if group=="AR" else export_cache(run,dest)
            save_json(dest/"report.json",dict(job=name,binding=binding,checkpoint_sha256=digest(checkpoint),
                      evaluation_environment=dict(torch=str(torch.__version__),numpy=np.__version__,
                                                  os=platform.platform(),threads=torch.get_num_threads()),
                      measure_source_sha256=digest(Path(__file__)),result=result,seconds=time.monotonic()-start))
            print(name,round(time.monotonic()-start,2),flush=True)
        except Exception as exc:
            save_json(dest/"failure.json",dict(exception=type(exc).__name__,message=str(exc)))
            raise


if __name__=="__main__":
    main()
