"""Inspect all 16 B networks and isolate the first three backward passes. No registered runs."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
from importlib import metadata
import io
import json
import math
import os
from pathlib import Path
import platform
import re
import sys
import traceback
from urllib.parse import unquote

import numpy as np
from PIL import __version__ as pillow_version
import torch
from torch import nn

import b_inputs as inputs
from b_models import (LAB, MODELS, NULL, Attention, construct, condition_ids, generator,
                      layout_for, time_features, unpatch)

BASE = "D64-L4-P2"
VARIANTS = (BASE, BASE+"-random-mod", BASE+"-random-head", BASE+"-random-both")
SEEDS = (101,202,303)
LOCK = LAB/"requirements-cpu-win-py312.txt"


def setup():
    if not __debug__:
        raise RuntimeError("Run without -O")
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.manual_seed(123)
    torch.use_deterministic_algorithms(True)


def environment(wheels):
    if (sys.version_info[:2]!=(3,12) or str(torch.__version__)!="2.9.1+cpu" or
            np.__version__!="1.26.4" or pillow_version!="12.0.0"):
        raise RuntimeError("Use the pinned CPU environment")
    versions = {}
    for line in LOCK.read_text(encoding="utf8").splitlines():
        if not line or line.startswith("#"):
            continue
        name,url,identity = re.fullmatch(r"(\S+) @ (https://\S+) --hash=sha256:([0-9a-f]{64})",line).groups()
        filename = unquote(url.rsplit("/",1)[1])
        expected = filename.split("-")[1]
        if metadata.version(name)!=expected or inputs.digest(wheels/filename)!=identity:
            raise ValueError("Package identity mismatch: "+name)
        versions[name] = dict(version=expected,filename=filename,sha256=identity)
    assert len(versions)==13
    clipping = Path(torch.__file__).parent/"nn/utils/clip_grad.py"
    return dict(python=platform.python_version(),base_executable_sha256=inputs.digest(sys._base_executable),
                os=platform.platform(),cpu=platform.processor(),logical_cpus=os.cpu_count(),device="cpu",
                cuda=torch.version.cuda,cudnn=torch.backends.cudnn.version(),packages=versions,
                deterministic=torch.are_deterministic_algorithms_enabled(),threads=torch.get_num_threads(),
                interop=torch.get_num_interop_threads(),clip_grad_source=inputs.digest(clipping),
                torch_build_sha256=sha256(torch.__config__.show().encode()).hexdigest())


def tensor_sha(x):
    return sha256(x.detach().cpu().contiguous().numpy().tobytes()).hexdigest()


def norm(x):
    return torch.linalg.vector_norm(x.detach().double()).item()


def save(path, data):
    path.write_bytes((json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode("utf8"))


def clip(model):
    return torch.nn.utils.clip_grad_norm_(model.parameters(),max_norm=1.,norm_type=2.,
                                          error_if_nonfinite=True,foreach=False)


def measure(net, args):
    # Observe actual linear/conv output extents. Attention matmuls are counted separately.
    costs = {}
    hooks = []
    def watch(name):
        def record(module,arguments,y):
            if isinstance(module,Attention):
                q = arguments[0]
                k = arguments[1] if module.cross else q
                per_image = 2*q.shape[1]*k.shape[1]*q.shape[2]
            else:
                per_image = y[0].numel()*module.weight[0].numel()
            if name in costs:
                raise ValueError("Unexpected repeated layer: "+name)
            costs[name] = per_image
        return record
    for name,module in net.named_modules():
        if isinstance(module,(nn.Conv2d,nn.Linear,Attention)):
            hooks.append(module.register_forward_hook(watch(name)))
    try:
        y = net(*args)
    finally:
        for hook in hooks:
            hook.remove()
    return y,costs


def probe_data():
    ids,images,labels = inputs.training_rows()
    selected = [0,144]
    k = torch.tensor([63,191])
    synthetic = torch.arange(512,dtype=torch.float32).reshape(2,4,8,8).remainder(67)/33-1
    f64,table = inputs.schedule()
    batches = {}
    for domain,clean in (("LAT",synthetic),("PIX",images[selected])):
        eps = torch.randn(clean.shape,generator=generator("probe",domain,"epsilon"))
        noisy = inputs.noisy(clean,eps,k,table)
        batches[domain] = ((noisy,k,labels[selected]),eps)
    batches["AE"] = ((images[selected],),images[selected])
    info = dict(ids=[ids[i] for i in selected],given=labels[selected].tolist(),network_k=k.tolist(),
                math_times=(k+1).tolist(),latent_source="Synthetic 2x4x8x8 coordinate ramp. No encoder cache.",
                pixel_train_terminal_kl=inputs.terminal_kl(images,f64[2,-1]),latent_train_terminal_kl=None)
    return batches,info


def layout_probe(name,batch,shared):
    args,target = batch
    rng = torch.get_rng_state()
    net = construct(name,101)
    assert torch.equal(rng,torch.get_rng_state())
    variables = layout_for(name)
    state = net.state_dict()
    names = {}
    for spec in variables["variables"]:
        key = spec["name"]
        x = state[key]
        assert torch.isfinite(x).all() and x.numel()==spec["elements"]
        identity = (name=="AE",key,tuple(x.shape),spec["init"])
        checksum = tensor_sha(x)
        assert shared.setdefault(identity,checksum)==checksum
        names[key] = dict(init=spec["init"],shape=list(x.shape),sha256=checksum)
    trainable = sum(p.numel() for p in net.parameters())
    frozen = sum(b.numel() for b in net.buffers())
    assert trainable == variables["trainable_parameters"] and frozen == variables["fixed_state_values"]
    y,costs = measure(net,args)
    assert sum(costs.values()) == variables["principal_forward_macs_per_sample"]
    assert y.shape==target.shape and y.isfinite().all()
    zero = not bool(y.count_nonzero())
    assert zero==(name!="AE" and not MODELS[name]["config"].get("random_head",False))
    loss = (y-target).square().mean()
    loss.backward()
    for key,p in net.named_parameters():
        assert p.grad is not None and p.grad.isfinite().all()
        names[key]["gradient_l2"] = norm(p.grad)
    nonzero = [key for key,v in names.items() if v.get("gradient_l2",0)>0]
    if zero:
        assert set(nonzero)=={"final.head.weight","final.head.bias"}
    raw_norm = clip(net).item()
    assert math.isfinite(raw_norm) and raw_norm>0
    buffer = io.BytesIO()
    torch.save(net.state_dict(),buffer)
    buffer.seek(0)
    other = construct(name,303)
    other.load_state_dict(torch.load(buffer,map_location="cpu",weights_only=True),strict=True)
    assert all(torch.equal(x,other.state_dict()[key]) for key,x in state.items())
    with torch.no_grad():
        assert torch.equal(y,other.eval()(*args))
    return dict(parameters=trainable,fixed_values=frozen,per_image_macs=sum(costs.values()),
                operations=costs,output_shape=list(y.shape),output_sha256=tensor_sha(y),output_zero=zero,
                loss=loss.item(),preclip_l2=raw_norm,gradients=sum(p.grad is not None for p in net.parameters()),
                nonzero_gradients=len(nonzero),reload_identical=True,variables=names)


def trace(name,seed,batch):
    args,target = batch
    net = construct(name,seed)
    optimizer = torch.optim.Adam(net.parameters(),lr=2e-4,betas=(.9,.999),eps=1e-8,weight_decay=0,
                                 amsgrad=False,foreach=False,fused=False)
    params = dict(net.named_parameters())
    keys = {"head":"final.head.weight","final_mod":"final.modulation.weight",
            "qkv":"blocks.0.self_attention.qkv.weight","mlp":"blocks.0.mlp.fc1.weight",
            "patch":"patch.weight","time":"time.fc1.weight"}
    initial = {k:tensor_sha(v) for k,v in net.state_dict().items()}
    snapshots = []
    head_inputs = []
    handle = net.final.head.register_forward_pre_hook(lambda _module, args: head_inputs.append(args[0].detach()))
    for i in range(3):
        optimizer.zero_grad(set_to_none=True)
        out = net(*args)
        err = (out-target).square().mean()
        err.backward()
        assert err.isfinite() and all(p.grad is not None and p.grad.isfinite().all() for p in params.values())
        gradient = {label:norm(params[key].grad) for label,key in keys.items()}
        for part,g in zip(("attn_shift","attn_scale","attn_gate","mlp_shift","mlp_scale","mlp_gate"),
                          net.blocks[0].modulation.weight.grad.chunk(6),strict=True):
            gradient[part] = norm(g)
        nonzero = [key for key,p in params.items() if p.grad.count_nonzero()]
        # dMSE/dW = sum over examples and image tokens of dMSE/dY times the head input.
        # Trace the unpatching index directly instead of calling the model's inverse rearrangement.
        with torch.no_grad():
            dy = 2*(out-target)/out.numel()
            packed = dy.unfold(2,2,2).unfold(3,2,2).permute(0,2,3,4,5,1).reshape(2,16,16)
            manual = torch.einsum("bto,bti->oi",packed.double(),head_inputs[-1].double())
            torch.testing.assert_close(manual,net.final.head.weight.grad.double(),atol=1e-7,rtol=1e-5)
            head_error = (manual-net.final.head.weight.grad.double()).abs().max().item()
        total = clip(net).item()
        snapshots.append(dict(backward=i+1,updates_before=i,loss=err.item(),gradients=gradient,
                              nonzero=len(nonzero),nonzero_names=nonzero,preclip_l2=total,
                              manual_head_max_error=head_error,output_sha256=tensor_sha(out)))
        if i!=2:
            optimizer.step()
            assert all(p.isfinite().all() for p in params.values())
            assert all(v.isfinite().all() for state in optimizer.state.values() for v in state.values())
    handle.remove()
    assert initial["position"]==tensor_sha(net.position) and len(params)==54
    return dict(model=name,seed=seed,updates=2,steps=snapshots),initial


def gradient_grid(batch):
    result = []
    for seed in SEEDS:
        records,states = zip(*(trace(name,seed,batch) for name in VARIANTS),strict=True)
        for key in states[0]:
            a,b,c,d = [state[key] for state in states]
            if key=="final.head.weight":
                assert a==b and c==d and a!=c
            elif key.startswith("blocks.") and key.endswith(".modulation.weight"):
                assert a==c and b==d and a!=b
            else:
                assert a==b==c==d, key
        result.extend(records)
    return dict(training_jobs=0,optimizer_updates=24,backward_passes=36,
                parameters_per_model=54,shared_input_sha256=tensor_sha(batch[0][0]),
                target_sha256=tensor_sha(batch[1]),records=result)


def controls(batches):
    bad = []
    def reject(label,fn):
        try:
            fn()
        except ValueError:
            bad.append(label)
        else:
            raise AssertionError(label)
    args,_ = batches["LAT"]
    x,k,ids = args
    model = construct(VARIANTS[-1],101).eval()
    mixed = condition_ids(ids,torch.tensor([False,True]))
    assert torch.equal(mixed[0],ids[0]) and mixed[1].tolist()==list(NULL)
    reject("dev",lambda:inputs.training_rows("dev"))
    reject("combination_holdout",lambda:inputs.training_rows("combination_holdout"))
    reject("partial_null",lambda:model(x,k,torch.tensor([[4,0,0,1],NULL])))
    reject("invalid_id",lambda:condition_ids(mixed,torch.tensor([False,True])))
    reject("cropped_edge",lambda:model(x[:,:,:7],k,ids))
    reject("index_256",lambda:time_features(k+256))
    reject("index_negative",lambda:time_features(-k))
    reject("steps_17",lambda:inputs.times(17))
    reject("zero_variance",lambda:inputs.scale_training(torch.ones_like(x)))
    reject("incomplete_grid",lambda:unpatch(torch.zeros(2,15,16),8,8,2,4))
    # Nonzero parameters only for the diagnostic. A zero prediction would conceal wiring mistakes.
    with torch.no_grad():
        base = model(x,k,ids)
        response = {}
        for i,label in enumerate(("orientation","shape","color","connection")):
            flipped = ids.clone()
            flipped[:,i] = (flipped[:,i]+1)%NULL[i]
            response[label] = norm(model(x,k,flipped)-base)
            assert response[label]>0
    class Spy(nn.Module):
        def __init__(self):
            super().__init__()
            self.batches = []

        def forward(self,z,indices,factors):
            self.batches.append(len(z))
            assert torch.equal(z[:2],x) and torch.equal(indices[:2],k) and torch.equal(factors[:2],ids)
            if len(z)>2:
                assert torch.equal(z[2:],x) and torch.equal(indices[2:],k)
                assert factors[2:].tolist()==[list(NULL)]*2
            values = torch.arange(1,z.shape[1]+1).view(1,-1,1,1).expand_as(z).float().clone()
            values[2:] *= -1
            return values
    cfg = {}
    for domain in ("LAT","PIX"):
        (x,k,ids),_ = batches[domain]
        spy = Spy().eval()
        single = inputs.guided(spy,x,k,ids,1)
        both = inputs.guided(spy,x,k,ids,3)
        assert spy.batches==[2,4] and torch.equal(both,5*single)
        cfg[domain] = both[0,:,0,0].tolist()
    f64,table = inputs.schedule()
    assert table.shape==(5,257) and table[:,0].tolist()==[0.,1.,1.,1.,0.]
    for count in (16,64):
        seq = inputs.times(count)
        assert len(seq)==count+1 and seq[:1]==[256] and seq[-2:]==[1,0]
        assert all(t>u for t,u in zip(seq,seq[1:]))
    y = torch.tensor([2.,-1.8,.2])
    eps = torch.tensor([-.1,.1,0.])
    raw = inputs.ddim_step(y,eps,64,0,table,"LAT")
    clipped = inputs.ddim_step(y,eps,64,0,table,"PIX")
    assert raw.abs().max()>1 and torch.equal(raw.clamp(-1,1),clipped)
    z = inputs.ddim_step(y,eps,64,32,table,"PIX")
    expected = table[3,32]*clipped+table[4,32]*(y-table[3,64]*clipped)/table[4,64]
    torch.testing.assert_close(z,expected,rtol=0,atol=2e-7)
    assert not torch.allclose(z,table[3,32]*clipped+table[4,32]*eps)
    latent = batches["LAT"][0][0]+1
    scale = inputs.scale_training(latent)["scale32"]
    error = float((latent*scale/scale-latent).abs().max())
    assert error<1e-6
    fixture = nn.Linear(2,1,bias=False)
    fixture.weight.grad = torch.tensor([[3.,4.]])
    initial_norm = clip(fixture)
    assert initial_norm.item()==5.
    expected_grad = torch.tensor([[3.,4.]])*(1./(initial_norm+1e-6))
    assert torch.equal(fixture.weight.grad,expected_grad)
    fixture.weight.grad[0,0] = float("inf")
    try:
        clip(fixture)
    except RuntimeError as exc:
        if "non-finite" not in str(exc):
            raise
        bad.append("nonfinite_gradient")
    else:
        raise AssertionError("Non-finite clipping was not rejected")
    return dict(rejected=bad,factor_change_l2=response,guided_channel_probe=cfg,
                clipped_three_four=expected_grad.tolist(),
                ddim_times={str(s):inputs.times(s) for s in (16,64)},terminal_abar=float(f64[2,-1]),
                synthetic_roundtrip_max_error=error,clipped_epsilon_recomputed=True)


def run(dest,wheels):
    dest.mkdir(exist_ok=False,parents=True)
    status = dict(started_at=datetime.now(timezone.utc).isoformat(),status="running",registered_jobs=0,
                  runtime_gate_satisfied=False, scope="Construction and finite isolated probes, not B training or image quality.")
    try:
        setup()
        save(dest/"environment.json",environment(wheels))
        status["contract_inputs"] = inputs.identities()
        status["source_hashes"] = {name:inputs.digest(LAB/name) for name in
                                   ("B_NUMERIC_DETAILS_V1.md","b-artifact-contract-v1.json",
                                    LOCK.name,"b_models.py","b_inputs.py","b_probe.py")}
        batches,info = probe_data()
        assert info["pixel_train_terminal_kl"]<=.01
        status["inputs"] = info
        shared,layouts = {},{}
        for name in ("AE",*MODELS):
            domain = "AE" if name=="AE" else MODELS[name]["representation"]
            layouts[name] = layout_probe(name,batches[domain],shared)
            print(name,*(layouts[name][k] for k in ("parameters","per_image_macs","gradients","nonzero_gradients")),flush=True)
        assert len(layouts)==16
        save(dest/"layouts.json",layouts)
        save(dest/"controls.json",controls(batches))
        save(dest/"gradients.json",gradient_grid(batches["LAT"]))
        status.update(status="complete",models=len(layouts),gradients=sum(r["gradients"] for r in layouts.values()),
                      unique_initializers=len(shared),diagnostic_updates=24)
    except Exception:
        status.update(status="failed",error=traceback.format_exc())
        raise
    finally:
        status["files"] = {p.name:inputs.digest(p) for p in sorted(dest.iterdir()) if p.is_file()}
        status["ended_at"] = datetime.now(timezone.utc).isoformat()
        save(dest/"manifest.json",status)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheels",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    opts = parser.parse_args()
    run(opts.out,opts.wheels)
