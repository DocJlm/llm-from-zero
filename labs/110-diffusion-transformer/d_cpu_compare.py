"""Lab110 D02. Compare one CPU FP32 batching profile to the per-example reference."""
import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
import shutil
import time
import traceback

from d_cpu_environment import PROFILES, configure, environment, memory, now, sources
import torch
import numpy as np
from b_inputs import LAB, MATERIAL, digest, identities, noisy, read, schedule, training_rows
from b_models import MODELS, condition_ids, construct, generator
from b_probe import clip, save, tensor_sha

CONFIGS = read(LAB/"d-profiles-v1.json")
JOBS = {r["id"]:r for r in read(LAB/"d-plan-v1.json")["jobs"]
        if r["group"]=="D02" and r["environment"] in PROFILES}
ATOL, RTOL = 1e-6, 1e-4


def verify_environment(directory,name,wheels,precision):
    root = directory/("D01-"+name)
    files = read(root/"manifest.json")
    assert set(files)=={"identity.json","plan.json","rank0.jsonl","resources.json","result.json"}
    for filename,identity in files.items():
        assert digest(root/filename)==identity["sha256"]
    identity = read(root/"identity.json")
    assert identity["precision"]==precision and identity["sources"]==sources()
    runtime = environment(wheels)
    if identity["environment"]!=runtime:
        changed = [k for k in set(runtime)|set(identity["environment"])
                   if runtime.get(k)!=identity["environment"].get(k)]
        raise ValueError("Changed environment fields: "+", ".join(sorted(changed)))
    result = read(root/"result.json")
    assert result["job"]==root.name and result["status"]=="completed"
    assert result["capabilities"]["fp32"]==result["capabilities"]["strict_determinism_probed_ops"]=="pass"
    return identity,digest(root/"manifest.json")


def batches(name):
    ids,images,labels = training_rows()
    _,table = schedule()
    domain = "PIX" if name=="AE" else MODELS[name]["representation"]
    if name!="AE":
        clock,noise,drop = [generator("stream",101,"D-diagnostic-"+s) for s in ("time","noise_"+domain,"drop")]
    for u in range(5):
        indices = (24*u+torch.arange(24))%288
        images_used = images[indices]
        info = dict(u=u,ids=[ids[i] for i in indices.tolist()],valid=24 if u<4 else 17)
        if name=="AE":
            args = (images_used,)
            target = images_used
        else:
            if domain=="PIX":
                clean = images_used
            else:
                i,c,y,x = torch.meshgrid(torch.arange(24),torch.arange(4),torch.arange(8),torch.arange(8),indexing="ij")
                clean = (((37*i+11*c+3*y+5*x+7*u)%257)-128).float()/64
            k = torch.randint(0,256,(24,),generator=clock)
            target = torch.randn(clean.shape,generator=noise)
            mask = torch.rand(24,generator=drop)<.1
            args = (noisy(clean,target,k,table),k,condition_ids(labels[indices],mask))
            info.update(dropped=mask.tolist(),clean_sha256=tensor_sha(clean))
        info.update(argument_hashes=[tensor_sha(a) for a in args],target_sha256=tensor_sha(target))
        yield info,args,target


def frozen(state):
    return {k:v.detach().clone() for k,v in state.items()}


def check_finite(values):
    if not all(torch.isfinite(v).all() for v in values):
        raise FloatingPointError("Non-finite state")


def make_state(name):
    net = construct(name,101).train()
    optimizer = torch.optim.Adam(net.parameters(),lr=2e-4,betas=(.9,.999),eps=1e-8,
                                 weight_decay=0,amsgrad=False,foreach=False,fused=False)
    ema = {} if name=="AE" else frozen(net.state_dict())
    return net,optimizer,ema


def backward(net,args,target,valid,micro):
    net.zero_grad(set_to_none=True)
    values = []
    assert valid in (17,24) and micro in (1,2,24)
    for start in range(0,24,micro):
        part = slice(start,start+micro)
        loss = (net(*(x[part] for x in args))-target[part]).square().flatten(1).mean(1)
        assert loss.dtype==torch.float32 and loss.isfinite().all()
        mask = torch.arange(start,start+micro)<valid
        (loss.masked_fill(~mask,0).sum()*(1.0/valid)).backward()
        values.extend(loss.detach().tolist())
    gradients = {k:p.grad.detach().clone() for k,p in net.named_parameters() if p.grad is not None}
    missing = [k for k,p in net.named_parameters() if p.grad is None]
    check_finite(gradients.values())
    return gradients,dict(valid=valid,micro=micro,microbatches=24//micro,loss=math.fsum(values[:valid])/valid,
                          individual_losses=values,missing=missing,zero_tensors=sum(not bool(g.count_nonzero()) for g in gradients.values()))


@torch.no_grad()
def update(net,opt,ema,step):
    norm = clip(net).item()
    assert math.isfinite(norm)
    opt.step()
    moments = {}
    for key,param in net.named_parameters():
        state = opt.state[param]
        assert state["step"].item()==step
        for field in ("exp_avg","exp_avg_sq","step"):
            moments[key+"/"+field] = state[field]
        if ema:
            ema[key].mul_(.9999).add_(param,alpha=.0001)
    if ema:
        for key,value in net.named_buffers():
            ema[key].copy_(value)
    check_finite([*net.state_dict().values(),*moments.values(),*ema.values()])
    opt.zero_grad(set_to_none=True)
    return dict(raw=net.state_dict(),adam=moments,ema=ema),norm


def category(name):
    if "modulation." in name:
        return "modulation"
    if ".qkv." in name:
        return "qkv"
    if ".mlp." in name:
        return "mlp"
    if name.startswith(("time.","condition.")) or ".time." in name:
        return "condition"
    if name.startswith(("final.head.","decoder.out.")):
        return "head"
    if name=="position":
        return "fixed"
    return "other"


def compare(left,right):
    if left.keys()!=right.keys():
        raise ValueError("Different state keys")
    groups = {}
    for name,ref in left.items():
        test = right[name]
        assert test.dtype==ref.dtype==torch.float32 and test.shape==ref.shape
        a,b = ref.double().flatten(),test.double().flatten()
        delta = b-a
        diff = delta.abs()
        group = groups.setdefault(category(name),Counter())
        group.update(numel=a.numel(),ref_norm2=a.dot(a).item(),norm2=b.dot(b).item(),error2=delta.dot(delta).item(),
                     ref_zeros=int((a==0).sum()),zeros=int((b==0).sum()),
                     outside=int((diff>ATOL+RTOL*a.abs()).sum()),different=int((diff!=0).sum()))
        group["max_abs"]=max(group["max_abs"],diff.max().item())
    total = Counter()
    for values in groups.values():
        total.update(values)
    total["max_abs"] = max(v["max_abs"] for v in groups.values())
    def metrics(v):
        size = v["numel"]
        refnorm = math.sqrt(v["ref_norm2"])
        return dict(elements=size,reference_l2=refnorm,candidate_l2=math.sqrt(v["norm2"]),dtype="float32",
                    relative_l2=math.sqrt(v["error2"])/max(refnorm,1e-12),max_abs=v["max_abs"],
                    outside=v["outside"],different=v["different"],reference_zero_fraction=v["ref_zeros"]/size,
                    zero_fraction=v["zeros"]/size)
    return dict(total=metrics(total),groups={k:metrics(v) for k,v in groups.items()})


def encode(groups):
    return {group+"|"+k:v.detach().numpy() for group,values in groups.items() for k,v in values.items()}


def decode(path):
    result = {}
    with np.load(path,allow_pickle=False) as data:
        for key in data.files:
            group,name = key.split("|",1)
            result.setdefault(group,{})[name]=torch.from_numpy(data[key])
    return result


def run(options):
    if not __debug__:
        raise RuntimeError("Run without -O")
    job = JOBS[options.job]
    profile = job["environment"]
    name = job["model"]
    dest = options.out/job["id"]
    dest.mkdir(exist_ok=False,parents=True)
    start = time.monotonic()
    resources = []
    result = dict(job=job["id"],attempt=options.out.name,started_at=now(),status="running",
                  reference_updates=0,candidate_updates=0,tests=[],padded_tests=0)
    def event(phase,**kw):
        current = memory()
        resources.append(current)
        log = dict(phase=phase,seconds=time.monotonic()-start,memory=current,**kw)
        with (dest/"rank0.jsonl").open("a",encoding="utf8",newline="\n") as stream:
            stream.write(json.dumps(log,allow_nan=False)+"\n")
    try:
        event("after_import")
        precision = configure()
        env,gate = verify_environment(options.environment,profile,options.wheels,precision)
        config, = [r for r in CONFIGS["training_configs"] if r["id"]==job["config"]]
        assert config["global_batch"]==24 and config["precision"]=="fp32" and config["model"]==name
        assert job["depends_on"]==["D01-"+profile]
        micro = env["profile"]["microbatch"]
        assert micro*env["profile"]["accumulation"]==24 and micro in (24,2)
        bound, = [r for r in read(LAB/"d-resources-v1.json")["B_states"] if r["model"]==name]
        # Initial weights and 4 reference steps, 4 candidates, 2 padding tests and JSON/input allowance.
        payload = 12*bound["training_state_tensor_lower_bytes"] + 32*2**20
        reservation = math.ceil(1.25*payload) + 2*2**30
        initial_free = shutil.disk_usage(dest).free
        save(dest/"plan.json",dict(job=job,config=config,wall_seconds=3600,estimated_payload_bytes=payload,
                                    reservation_bytes=reservation,element_atol=ATOL,element_rtol=RTOL,gradient_relative_l2=1e-4,
                                    padded="Fifth batch, frozen reference after step 4. Slots 0..16 valid, rest masked. No update."))
        save(dest/"identity.json",dict(environment=env,dependency_sha256=gate,source_sha256=digest(__file__),
            b_inputs=identities(),train_hashes={n:digest(MATERIAL/n) for n in ("train.npy","train.jsonl")},
            disk_free_before=initial_free,cache=None,seed=101))
        if initial_free<reservation:
            raise OSError("Insufficient reserved space")
        anchor = None
        for side,m in (("reference",1),("candidate",micro)):
            net,opt,ema = make_state(name)
            init = {k:tensor_sha(v) for k,v in net.state_dict().items()}
            if side=="reference":
                save(dest/"initial.json",init)
            else:
                assert init==read(dest/"initial.json")
            event(side+"_start",profile=profile,micro=m)
            for info,args,target in batches(name):
                if time.monotonic()-start>=3600 or shutil.disk_usage(dest).free<2*2**30:
                    raise TimeoutError("Resource boundary reached")
                step = info["u"]+1
                valid = info["valid"]
                if valid==17:
                    # Freeze exactly the same reference parameters for both padding paths.
                    if side=="reference":
                        anchor=frozen(net.state_dict())
                    net.load_state_dict(anchor,strict=True)
                if side=="reference":
                    save(dest/f"batch-{step}.json",info)
                else:
                    assert info==read(dest/f"batch-{step}.json")
                grads,stats=backward(net,args,target,valid,m)
                if stats["missing"]:
                    event(side,step=step,**stats)
                    raise ValueError("Unexpected missing gradient")
                assert all(g.dtype==torch.float32 for g in grads.values())
                if valid==24:
                    state,preclip=update(net,opt,ema,step)
                    result[side+"_updates"]+=1
                else:
                    state,preclip={},None
                    assert all(torch.equal(t,anchor[k]) for k,t in net.state_dict().items())
                    result["padded_tests"]+=1
                groups={"gradient":grads,**state}
                # These are analysis tensors, not optimizer checkpoints for resuming a run.
                arrays=encode(groups)
                if side=="reference":
                    arrays.update({f"batch|arg{i}":a.numpy() for i,a in enumerate(args)})
                    arrays["batch|target"]=target.numpy()
                path=dest/f"{side}-{step}.npz"
                np.savez_compressed(path,**arrays)
                event(side,step=step,preclip_norm=preclip,updated=valid==24,ema_updated=valid==24 and bool(ema),
                      sha256=digest(path),**stats)
                if side=="candidate":
                    ref=decode(dest/f"reference-{step}.npz")
                    batch=ref.pop("batch")
                    assert all(torch.equal(batch[f"arg{i}"],a) for i,a in enumerate(args)) and torch.equal(batch["target"],target)
                    assert set(ref)=={k for k,v in groups.items() if v}
                    comparison={k:compare(ref[k],groups[k]) for k in ref}
                    if "position" in init:
                        for source in ("raw","ema"):
                            if source in ref:
                                assert torch.equal(ref[source]["position"],groups[source]["position"])
                                assert tensor_sha(groups[source]["position"])==init["position"]
                    metric=comparison["gradient"]["total"]
                    ok=metric["outside"]==0 and metric["relative_l2"]<=RTOL
                    result["tests"].append(dict(step=step,valid=valid,gradient_pass=ok,metrics=comparison))
                    del ref,comparison
            del net,opt,ema,groups,state,arrays,grads
        assert result["padded_tests"]==2 and result["reference_updates"]==result["candidate_updates"]==4
        result.update(status="completed",gradient_pass=all(t["gradient_pass"] for t in result["tests"]),
                      scope="Tolerance verdict is for pre-clip gradients. Raw, Adam and EMA differences are separate diagnostics.")
    except Exception as exc:
        result.update(status="interrupted" if isinstance(exc,TimeoutError) else "failed",error=traceback.format_exc())
        raise
    finally:
        event("end",status=result["status"])
        result["ended_at"]=now()
        save(dest/"result.json",result)
        save(dest/"resources.json",dict(boundary="Single CPU process after imports. Includes saved tensors and checks.",
             peak_process_bytes=resources[-1]["process_peak_bytes"],sampled_peak=max(v["rank0_working_set_bytes"] for v in resources),
             min_available_bytes=min(v["available_system_bytes"] for v in resources),gpu_allocated=None,gpu_reserved=None,
             elapsed_seconds=time.monotonic()-start))
        save(dest/"manifest.json",{f.name:dict(bytes=f.stat().st_size,sha256=digest(f)) for f in sorted(dest.iterdir())})
    print(job["id"],result["status"],result["gradient_pass"],[t["metrics"]["gradient"]["total"]["outside"] for t in result["tests"]])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--environment",type=Path,required=True)
    parser.add_argument("--wheels",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--job",choices=JOBS,required=True)
    run(parser.parse_args())
