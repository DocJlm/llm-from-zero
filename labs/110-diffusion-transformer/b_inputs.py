"""Frozen training-only input aperture, time coefficients and deterministic DDIM step."""
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np
import torch

from b_models import LAB, NULL

ROOT = LAB.parents[1]
MATERIAL = LAB / "results/materials-first-v1"


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def checked_path(record):
    path = (ROOT/record["path"]).resolve()
    if not path.is_relative_to(LAB) or path.stat().st_size!=record["bytes"] or digest(path)!=record["sha256"]:
        raise ValueError("Unrecognized input: "+record["path"])
    return path


def identities():
    records = read(LAB/"b-artifact-contract-v1.json")["sources"]
    hashes = {checked_path(record).relative_to(ROOT).as_posix():record["sha256"] for record in records}
    if len(hashes)!=10:
        raise ValueError("Missing original contract inputs")
    return hashes


def training_rows(split="train"):
    if split!="train":
        raise ValueError("Only train rows may enter this path")
    records = read(MATERIAL/"report.json")["artifacts"]
    allowed = {Path(r["path"]).name: checked_path(r) for r in records
               if r["path"] in {(MATERIAL/n).relative_to(ROOT).as_posix() for n in ("train.npy","train.jsonl")}}
    rows = [json.loads(b) for b in allowed["train.jsonl"].read_bytes().splitlines()]
    rgb = np.load(allowed["train.npy"],allow_pickle=False)
    if rgb.dtype!=np.uint8 or rgb.shape!=(288,32,32,3) or len(rows)!=288:
        raise ValueError("Incorrect training inputs")
    ids = [r["id"] for r in rows]
    if ids!=sorted(set(ids)):
        raise ValueError("Training IDs must be unique and sorted")
    for i,row in enumerate(rows):
        if (row["row"]!=i or row["split"]!="train" or
                sha256(rgb[i].tobytes()).hexdigest()!=row["pixel_sha256"]):
            raise ValueError("Training row identity mismatch")
    factors = torch.tensor([r["condition"] for r in rows],dtype=torch.long)
    if factors.shape!=(288,4) or (factors<0).any() or (factors>=torch.tensor(NULL)).any():
        raise ValueError("Invalid factors")
    return ids,torch.from_numpy(rgb).permute(0,3,1,2).contiguous().float()/127.5-1,factors


def schedule():
    beta = np.zeros(257,dtype=np.float64)
    beta[1:] = np.linspace(.0001,.1,256,dtype=np.float64)
    alpha = 1-beta
    abar = np.cumprod(alpha)
    table = np.stack((beta,alpha,abar,np.sqrt(abar),np.sqrt(1-abar)))
    return table,torch.from_numpy(table.astype(np.float32))


def noisy(clean,epsilon,k,table):
    if (clean.shape!=epsilon.shape or k.shape!=(len(clean),) or k.dtype!=torch.long
            or (k<0).any() or (k>=256).any()):
        raise ValueError("Invalid noise batch")
    return table[3,k+1,None,None,None]*clean + table[4,k+1,None,None,None]*epsilon


def terminal_kl(data,abar):
    if not 0<abar<1 or not data.isfinite().all():
        raise ValueError("Invalid endpoint")
    d = data[0].numel()
    norm2 = data.double().flatten(1).square().sum(1).mean().item()
    return .5*(abar*norm2+d*(-abar-math.log1p(-abar)))


def scale_training(u):
    if u.dtype!=torch.float32 or u.ndim!=4 or u.shape[1:]!=(4,8,8) or not u.isfinite().all():
        raise ValueError("Invalid latent rows")
    a = u.double()
    mu = a.mean()
    variance = (a-mu).square().mean().item()
    if variance<=1e-12:
        raise ValueError("Insufficient variance")
    scale = 1/math.sqrt(variance)
    return dict(mean=mu.item(),variance=variance,mean_square=a.square().mean().item(),
                scale64=scale,scale32=torch.tensor(scale,dtype=torch.float32).item())


def times(steps):
    if steps not in (16,64):
        raise ValueError("Unexpected DDIM length")
    return [1+i*255//(steps-1) for i in reversed(range(steps))]+[0]


@torch.no_grad()
def guided(model, x, k, factors, strength):
    if model.training or strength not in (1,3):
        raise ValueError("Use eval mode and a registered scale")
    if strength==1:
        return model(x,k,factors)
    null = factors.new_tensor(NULL).expand_as(factors)
    paired = model(torch.cat((x,x)),torch.cat((k,k)),torch.cat((factors,null)))
    given,empty = paired.chunk(2,dim=0)
    return empty+strength*(given-empty)


def ddim_step(x,eps,t,u,table,representation):
    if not (0<=u<t<=256 and x.shape==eps.shape and representation in ("LAT","PIX")):
        raise ValueError("Invalid DDIM transition")
    estimate = (x-table[4,t]*eps)/table[3,t]
    if representation=="PIX":
        estimate = estimate.clamp(-1,1)
        eps = (x-table[3,t]*estimate)/table[4,t]
    if u==0:
        return estimate
    return table[3,u]*estimate + table[4,u]*eps
