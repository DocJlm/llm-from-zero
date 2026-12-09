"""D03, CPU only. A committed directory contains exactly one rank at an update boundary."""
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import struct
from tempfile import TemporaryDirectory

import numpy as np
import torch

from b_inputs import digest, read, noisy, schedule, training_rows
from b_models import generator, MODELS, condition_ids
from b_probe import tensor_sha
from d_cpu_compare import backward, check_finite, make_state, update

VERSION = "Lab110-D03-cpu-v1"


def fingerprint(value):
    """Hash state structure, scalar bits, tensor types, shapes and element bytes, not pickle bytes."""
    h = sha256()
    def visit(x):
        if isinstance(x,torch.Tensor):
            if x.device.type!="cpu":
                raise ValueError("Non-CPU checkpoint")
            h.update(b"T")
            visit(str(x.dtype))
            visit(tuple(x.shape))
            h.update(x.detach().contiguous().numpy().tobytes())
        elif isinstance(x,dict):
            h.update(b"D")
            visit(len(x))
            for key in sorted(x,key=lambda v:(type(v).__name__,v)):
                visit(key)
                visit(x[key])
        elif isinstance(x,(list,tuple)):
            h.update(b"L" if isinstance(x,list) else b"U")
            visit(len(x))
            for y in x:
                visit(y)
        elif isinstance(x,float):
            h.update(b"F"+struct.pack("!d",x))
        elif x is None or isinstance(x,(bool,int,str)):
            raw = json.dumps(x,ensure_ascii=True).encode("ascii")
            h.update(b"S"+struct.pack("!Q",len(raw))+raw)
        else:
            raise TypeError(type(x))
    visit(value)
    return h.hexdigest()


def random_state(local):
    engine,keys,cursor,flag,cached = np.random.get_state()
    return dict(local={name:g.get_state() for name,g in local.items()},
                python=random.getstate(),numpy=(engine,keys.tolist(),cursor,flag,cached),
                torch_cpu=torch.get_rng_state(),used_cuda={})


def restore_random(state,local):
    if local.keys()!=state["local"].keys() or state["used_cuda"]:
        raise ValueError("wrong_random_streams")
    for name,g in local.items():
        g.set_state(state["local"][name])
    random.setstate(state["python"])
    engine,keys,cursor,flag,cached = state["numpy"]
    np.random.set_state((engine,np.asarray(keys,dtype=np.uint32),cursor,flag,cached))
    torch.set_rng_state(state["torch_cpu"])


def atomic(path,write):
    temp=path.with_suffix(path.suffix+".partial")
    if path.exists():
        raise FileExistsError(path)
    with temp.open("xb") as f:
        write(f)
        f.flush()
        os.fsync(f.fileno())
    temp.replace(path)


def publish(folder,state):
    if state["pending_microbatches"]!=0 or state["attempts"]!=state["completed"]:
        raise ValueError("partial_window")
    folder.mkdir(parents=True,exist_ok=False)
    shard=folder/"rank0.pt"
    atomic(shard,lambda f:torch.save(state,f))
    checks=read_state(shard)
    if fingerprint(checks)!=fingerprint(state):
        raise ValueError("failed_readback")
    commit = dict(version=VERSION,world=1,step=state["completed"],identity=state["identity"],
                  ranks=[dict(rank=0,name=shard.name,step=checks["completed"],
                              bytes=shard.stat().st_size,sha256=digest(shard))])
    atomic(folder/"COMMITTED.json",lambda f:f.write((json.dumps(commit,indent=2)+"\n").encode("utf8")))


def read_state(path):
    return torch.load(path,map_location="cpu",weights_only=True)


def committed(folder,identity,step):
    marker=folder/"COMMITTED.json"
    if not marker.is_file():
        raise ValueError("missing_commit")
    info=read(marker)
    if info["version"]!=VERSION or info["identity"]!=identity:
        raise ValueError("wrong_identity")
    if info["world"]!=1 or len(info["ranks"])!=1 or info["ranks"][0]["rank"]!=0:
        raise ValueError("missing_rank")
    entry=info["ranks"][0]
    if entry["name"]!="rank0.pt" or not (folder/"rank0.pt").is_file():
        raise ValueError("missing_rank")
    if entry["step"]!=step or info["step"]!=step:
        raise ValueError("wrong_step")
    path=folder/"rank0.pt"
    if path.stat().st_size!=entry["bytes"] or digest(path)!=entry["sha256"]:
        raise ValueError("bad_hash")
    state=read_state(path)
    if state["version"]!=VERSION or state["rank"]!=0 or state["identity"]!=identity:
        raise ValueError("wrong_identity")
    if state["pending_microbatches"]!=0 or state["attempts"]!=step or state["completed"]!=step:
        raise ValueError("partial_window")
    if state["epoch"]!=step//12 or state["cursor"]!=(step%12)*24 or state["order"]!=list(range(288)):
        raise ValueError("wrong_cursor")
    return state


def fault_checks(folder,identity,step):
    """Damage only temporary copies. Semantic counterexamples also carry recomputed file hashes."""
    original=committed(folder,identity,step)
    signature=fingerprint(original)
    failures={}
    with TemporaryDirectory(prefix="dit-d03-faults-") as temp:
        tmp=Path(temp)
        shard=tmp/"rank0.pt"
        marker=tmp/"COMMITTED.json"
        def reject(name,expected):
            try:
                committed(tmp,identity,step)
            except ValueError as exc:
                if str(exc)!=expected:
                    raise
                failures[name]=str(exc)
                return
            raise AssertionError(f"Invalid checkpoint accepted: {name}")
        info=read(folder/"COMMITTED.json")
        marker.write_text(json.dumps(info),encoding="utf8")
        reject("missing_rank","missing_rank")
        damaged=bytearray((folder/"rank0.pt").read_bytes())
        damaged[len(damaged)//2]^=1
        shard.write_bytes(damaged)
        reject("bad_hash","bad_hash")
        for label,values,error in (
            ("partial_window",dict(pending_microbatches=1),"partial_window"),
            ("wrong_identity",dict(identity="0"*64),"wrong_identity"),
            ("wrong_version",dict(version="v0"),"wrong_identity"),
            ("wrong_cursor",dict(cursor=0),"wrong_cursor")):
            torch.save({**original,**values},shard)
            info["ranks"][0].update(bytes=shard.stat().st_size,sha256=digest(shard))
            marker.write_text(json.dumps(info),encoding="utf8")
            reject(label,error)
        no_marker=tmp/"unfinished"
        no_marker.mkdir()
        # A complete, original rank file without the last commit is still unusable.
        (no_marker/"rank0.pt").write_bytes((folder/"rank0.pt").read_bytes())
        tmp=no_marker
        reject("missing_commit","missing_commit")
    assert fingerprint(committed(folder,identity,step))==signature
    return failures


class Training:
    def __init__(self,model,micro,identity):
        self.name,self.micro,self.identity=model,micro,identity
        self.domain="PIX" if model=="AE" else MODELS[model]["representation"]
        self.ids,self.images,self.labels=training_rows()
        self.table=schedule()[1]
        self.net,self.opt,self.ema=make_state(model)
        self.local={}
        if model!="AE":
            for key in ("time","noise_"+self.domain,"drop"):
                self.local[key]=generator("stream",101,"D-diagnostic-"+key)
        random.seed(101)
        np.random.seed(101)
        torch.manual_seed(101)
        self.completed=self.attempts=self.pending=0
        self.order=list(range(288))
        self.epoch=self.cursor=0
        self.initial={k:tensor_sha(v) for k,v in self.net.state_dict().items()}

    def snapshot(self):
        if any(p.grad is not None for p in self.net.parameters()) or self.pending!=0:
            raise ValueError("partial_window")
        return dict(version=VERSION,rank=0,identity=self.identity,model=self.net.state_dict(),
                    optimizer=self.opt.state_dict(),ema=self.ema,scaler=None,completed=self.completed,
                    attempts=self.attempts,pending_microbatches=self.pending,epoch=self.epoch,
                    cursor=self.cursor,order=self.order,rng=random_state(self.local))

    def restore(self,state):
        if state["identity"]!=self.identity or state["scaler"] is not None:
            raise ValueError("wrong_identity")
        self.net.load_state_dict(state["model"],strict=True)
        self.opt.load_state_dict(state["optimizer"])
        if state["ema"].keys()!=self.ema.keys():
            raise ValueError("wrong_ema")
        for key,weight in self.ema.items():
            weight.copy_(state["ema"][key])
        self.completed,self.attempts=state["completed"],state["attempts"]
        self.epoch,self.cursor,self.order=state["epoch"],state["cursor"],state["order"]
        self.pending=state["pending_microbatches"]
        for p in self.net.parameters():
            values=self.opt.state[p]
            if values["step"].item()!=self.completed:
                raise ValueError("wrong_optimizer_step")
            check_finite(values.values())
        check_finite(self.net.state_dict().values())
        check_finite(self.ema.values())
        restore_random(state["rng"],self.local)
        if fingerprint(self.snapshot())!=fingerprint(state):
            raise ValueError("restore_mismatch")

    def batch(self):
        u=self.completed
        assert self.epoch==u//12 and self.cursor==(u%12)*24
        idx=torch.tensor(self.order[self.cursor:self.cursor+24])
        assert idx.tolist()==[(24*u+i)%288 for i in range(24)]
        info=dict(u=u,ids=[self.ids[i] for i in idx.tolist()],valid=24)
        if self.name=="AE":
            target=self.images[idx]
            args=(target,)
        else:
            if self.domain=="LAT":
                i,c,y,x=torch.meshgrid(torch.arange(24),torch.arange(4),torch.arange(8),torch.arange(8),indexing="ij")
                clean=(((37*i+11*c+3*y+5*x+7*u)%257)-128).float()/64
            else:
                clean=self.images[idx]
            k=torch.randint(0,256,(24,),generator=self.local["time"])
            target=torch.randn(clean.shape,generator=self.local["noise_"+self.domain])
            mask=torch.rand(24,generator=self.local["drop"])<.1
            args=(noisy(clean,target,k,self.table),k,condition_ids(self.labels[idx],mask))
            info.update(dropped=mask.tolist(),clean_sha256=tensor_sha(clean))
        info.update(argument_hashes=[tensor_sha(a) for a in args],target_sha256=tensor_sha(target))
        return info,args,target

    def advance(self):
        batch,args,target=self.batch()
        self.attempts+=1
        self.pending=24//self.micro
        gradients,stats=backward(self.net,args,target,24,self.micro)
        if stats["missing"]:
            raise RuntimeError("Missing trainable gradients")
        _,preclip=update(self.net,self.opt,self.ema,self.completed+1)
        self.pending=0
        self.completed+=1
        self.cursor+=24
        if self.cursor==len(self.order):
            self.epoch+=1
            self.cursor=0
        state=self.snapshot()
        if "position" in state["model"]:
            assert tensor_sha(self.ema["position"])==tensor_sha(state["model"]["position"])==self.initial["position"]
        return dict(step=self.completed,attempt=self.attempts,epoch=self.epoch,cursor=self.cursor,
                    batch=batch,loss_hex=stats["loss"].hex(),individual_losses_hex=[v.hex() for v in stats["individual_losses"]],
                    gradient_sha256=fingerprint(gradients),zero_tensors=stats["zero_tensors"],dtype="float32",
                    preclip_hex=preclip.hex(),model_sha256=fingerprint(state["model"]),
                    adam_sha256=fingerprint(state["optimizer"]),ema_sha256=fingerprint(self.ema) if self.ema else None,
                    rng_sha256=fingerprint(state["rng"]),ema_updated=bool(self.ema),optimizer_updated=True,
                    pending_microbatches=self.pending,scaler=None)
