"""Reconstruct D03 inputs from the frozen rules and compare actual checkpoints as nested values."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import struct

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/"labs/110-diffusion-transformer"
BASE = HERE/"part16-lab110"
CASES = BASE/"d03-v2"
INPUT = LAB/"results/materials-first-v1"


def read(p):
    return json.loads(p.read_bytes())


def file_sha(p):
    return sha256(p.read_bytes()).hexdigest()


def arr_sha(x):
    return sha256(x.cpu().numpy().tobytes(order="C")).hexdigest()


def exact(x,y):
    assert type(x)==type(y)
    if isinstance(x,torch.Tensor):
        assert x.shape==y.shape and x.dtype==y.dtype and x.isfinite().all()
        assert x.numpy().tobytes()==y.numpy().tobytes()
        return x.numel()
    if isinstance(x,dict):
        assert x.keys()==y.keys()
        return sum(exact(v,y[k]) for k,v in x.items())
    if isinstance(x,(tuple,list)):
        return sum(exact(a,b) for a,b in zip(x,y,strict=True))
    if isinstance(x,float):
        assert struct.pack("<d",x)==struct.pack("<d",y)
    else:
        assert x==y
    return 0


def stream(key):
    h=sha256(("Lab110/B/v1|stream|101|D-diagnostic-"+key).encode()).hexdigest()[:16]
    return torch.Generator(device="cpu").manual_seed(int(h,16)&((1<<63)-1))


def expected_inputs(domain,count=20):
    rows=[json.loads(s) for s in (INPUT/"train.jsonl").read_bytes().splitlines()]
    pixels=torch.from_numpy(np.load(INPUT/"train.npy",allow_pickle=False).transpose(0,3,1,2).copy()).float()/127.5-1
    states,history={},[]
    streams={} if domain=="AE" else {n:stream(n) for n in ("time","noise_"+domain,"drop")}
    alphas=np.r_[1.,np.cumprod(1-np.linspace(.0001,.1,256))]
    clean_coef=torch.from_numpy(np.sqrt(alphas).astype("float32"))
    noise_coef=torch.from_numpy(np.sqrt(1-alphas).astype("float32"))
    for step in range(1,count+1):
        u=step-1
        i=24*(u%12)
        part=rows[i:i+24]
        info=dict(u=u,ids=[r["id"] for r in part],valid=24)
        if domain=="AE":
            target=pixels[i:i+24]
            args=[target]
        else:
            k=torch.randint(0,256,(24,),generator=streams["time"])
            if domain=="LAT":
                slot,ch,y,x=np.indices((24,4,8,8))
                clean=torch.from_numpy(((((37*slot+11*ch+3*y+5*x+7*u)%257)-128)/64).astype("float32"))
            else:
                clean=pixels[i:i+24]
            target=torch.randn(clean.shape,generator=streams["noise_"+domain])
            mask=torch.rand(24,generator=streams["drop"])<.1
            factors=torch.tensor([[4,2,2,2] if omit else row["condition"] for omit,row in zip(mask,part,strict=True)])
            noisy=clean*clean_coef[k+1].view(24,1,1,1)+target*noise_coef[k+1].view(24,1,1,1)
            args=[noisy,k,factors]
            info.update(dropped=mask.tolist(),clean_sha256=arr_sha(clean))
        info.update(argument_hashes=[arr_sha(a) for a in args],target_sha256=arr_sha(target))
        history.append(info)
        if step in (7,20,count):
            states[step]={n:s.get_state() for n,s in streams.items()}
    return history,states


def verify(job,expected):
    root=CASES/job["id"]
    files=read(root/"manifest.json")
    assert set(files)=={p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and p.name!="manifest.json"}
    for name,r in files.items():
        p=root/name
        assert p.stat().st_size==r["bytes"] and file_sha(p)==r["sha256"]
    binding=read(root/"identity.json")
    assert job==binding["job"]==read(root/"plan.json")["job"]
    assert binding["environment"]["profile"]["id"]==job["environment"]
    for n,h in binding["sources"].items():
        assert file_sha(LAB/n)==h
    for n,h in binding["training_inputs"].items():
        assert file_sha(INPUT/n)==h
    assert binding["d02_sha256"]==file_sha(BASE/"d02-v1"/job["depends_on"][0]/"manifest.json")
    assert binding["audit_sha256"]==file_sha(HERE/"part16-lab110-d02-audit.json")
    assert binding["d01_sha256"]==file_sha(BASE/"environment-v2"/("D01-"+job["environment"])/"manifest.json")
    domain="AE" if job["model"]=="AE" else ("PIX" if job["model"].endswith("PIX") else "LAT")
    samples,streams=expected[domain]
    process,checkpoints,lines={},{},{}
    result=read(root/"result.json")
    assert result["status"]=="completed" and result["actual_updates"]==40 and result["presentations"]==960
    for phase,lo,hi in (("continuous",0,20),("prefix",0,7),("suffix",7,20)):
        folder=root/phase
        proc=read(folder/"process.json")
        process[phase]=proc
        assert proc["spawned_pid"] in (proc["pid"],proc["direct_parent"])
        assert proc["start"]==lo and proc["target"]==hi and proc["actual_steps"]==hi-lo
        trace=(folder/"rank0.jsonl").read_bytes().splitlines()
        lines[phase]=trace
        assert len(trace)==hi-lo
        for step,line in enumerate(trace,lo+1):
            r=json.loads(line)
            assert r["step"]==r["attempt"]==step and r["batch"]==samples[step-1]
            assert (r["epoch"],r["cursor"])==(step//12,step%12*24)
            assert r["pending_microbatches"]==0 and r["optimizer_updated"]
            assert r["ema_updated"]==(domain!="AE")
            losses=[float.fromhex(v) for v in r["individual_losses_hex"]]
            assert len(losses)==24 and all(math.isfinite(x) for x in losses)
            assert (math.fsum(losses)/24).hex()==r["loss_hex"]
        manifest=read(folder/"checkpoint/COMMITTED.json")
        rank,=manifest["ranks"]
        path=folder/"checkpoint/rank0.pt"
        assert rank["rank"]==0 and rank["name"]==path.name and manifest["world"]==1
        assert manifest["step"]==rank["step"]==hi
        assert rank["sha256"]==file_sha(path) and rank["bytes"]==path.stat().st_size
        state=torch.load(path,map_location="cpu",weights_only=True)
        assert manifest["identity"]==state["identity"]==file_sha(root/"identity.json")
        assert state["completed"]==state["attempts"]==hi and state["pending_microbatches"]==0
        assert state["cursor"]==hi%12*24 and state["epoch"]==hi//12 and state["order"]==list(range(288))
        assert state["scaler"] is None and state["rng"]["used_cuda"]=={}
        exact(state["rng"]["local"],streams[hi])
        params=state["optimizer"]["state"]
        assert len(params)==len(state["model"])-int("position" in state["model"])
        assert all(set(v)=={"step","exp_avg","exp_avg_sq"} and v["step"].item()==hi for v in params.values())
        if domain=="AE":
            assert not state["ema"]
        else:
            assert state["model"].keys()==state["ema"].keys()
            if "position" in state["model"]:
                exact(state["model"]["position"],state["ema"]["position"])
        checkpoints[phase]=state
    assert process["prefix"]["pid"]!=process["suffix"]["pid"]
    assert process["prefix"]["ended_at"]<=process["suffix"]["started_at"]
    assert process["prefix"]["final_state_sha256"]==process["suffix"]["resume_sha256"]
    assert lines["continuous"]==lines["prefix"]+lines["suffix"]
    matched=exact(checkpoints["continuous"],checkpoints["suffix"])
    faults=read(root/"suffix/faults.json")
    assert faults==result["faults"] and set(job["commit_fault_checks"])<=faults.keys()
    assert {"missing_commit","wrong_version","wrong_cursor"}<=faults.keys()
    return dict(manifest_sha256=file_sha(root/"manifest.json"),final_tensor_elements=matched,
                final_state=result["final_sha256"],faults=list(faults),domain=domain,updates=40,
                suffix_equal=13,matched_records=20,prefix_pid=process["prefix"]["pid"],suffix_pid=process["suffix"]["pid"])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job",action="append")
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    if not __debug__:
        raise RuntimeError("Use without -O")
    torch.set_num_threads(1)
    planned=[r for r in read(LAB/"d-plan-v1.json")["jobs"] if r["group"]=="D03"
             and r["environment"] in ("B-cpu-full","B-cpu-accum")]
    assert len(planned)==32
    inputs={d:expected_inputs(d) for d in ("AE","LAT","PIX")}
    verified={}
    for job in planned:
        if args.job and job["id"] not in args.job:
            continue
        verified[job["id"]]=verify(job,inputs)
        print(job["id"],flush=True)
    if args.job:
        assert set(args.job)==verified.keys()
    results=dict(scope="Independent array bytes, all logged losses, reconstructed inputs, cursor, streams and final state. Single-process CPU only.",
                 profiles=len(verified),domains=dict(Counter(r["domain"] for r in verified.values())),
                 updates=sum(r["updates"] for r in verified.values()),paired_records=sum(r["matched_records"] for r in verified.values()),
                 paired_suffix=sum(r["suffix_equal"] for r in verified.values()),rejected=sum(len(r["faults"]) for r in verified.values()),
                 matched_tensor_elements=sum(r["final_tensor_elements"] for r in verified.values()),jobs=verified)
    args.out.write_bytes((json.dumps(results,indent=2)+"\n").encode())
    print({k:v for k,v in results.items() if k!="jobs"})


if __name__=="__main__":
    main()
