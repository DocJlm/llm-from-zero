"""Eight CPU windows for each condition. Restore from window four in a new interpreter."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
import torch
from infilling import PLAN, PLAN_ID, HERE, Model, setup, batch, objective, leakage


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def fingerprint(obj):
    state = sha256()
    def add(x):
        if torch.is_tensor(x):
            state.update(str((tuple(x.shape),x.dtype)).encode())
            state.update(x.detach().contiguous().numpy().tobytes())
        elif isinstance(x,dict):
            state.update(b"{")
            for key in sorted(x):
                add(key)
                add(x[key])
            state.update(b"}")
        elif isinstance(x,(list,tuple)):
            state.update(b"[")
            for child in x:
                add(child)
            state.update(b"]")
        else:
            state.update(repr(x).encode()+b"\0")
    add(obj)
    return state.hexdigest()


CODE = {p.name:digest(p) for p in (Path(__file__), HERE/"infilling.py")}


def init(seed, track):
    torch.manual_seed(seed)
    model = Model(track)
    named = dict(model.named_parameters())
    groups = {"word":[], "matrix":[], "other":[]}
    for name,p in named.items():
        key = "word" if name=="word.weight" else "matrix" if p.ndim==2 else "other"
        groups[key].append(p)
    params = [dict(params=ps, role=k, weight_decay=.1 if k=="matrix" or (k=="word" and model.tied) else 0.)
              for k,ps in groups.items()]
    opt = torch.optim.AdamW(params, lr=2e-6, betas=(.9,.98 if model.tied else .95),
                            eps=1e-6 if model.tied else 1e-8, foreach=False)
    assert len({id(p) for g in opt.param_groups for p in g["params"]}) == len(named)
    return model,opt


def identity(seed, track, step):
    return dict(plan=PLAN_ID, code=CODE, seed=seed, track=track, step=step, offset=4*step,
                targets=sum(PLAN["windows"][:step]), torch=str(torch.__version__), dtype="float32",
                schedule="linear warmup 1..100 to 2e-4", next_window=step+1)


def state(model, opt, seed, step):
    return dict(identity=identity(seed,model.track,step), weights=model.state_dict(),
                optimizer=opt.state_dict(), rng=torch.get_rng_state())


def restore(ckpt, seed, track):
    mid = PLAN["resume_after"]
    if ckpt["identity"] != identity(seed,track,mid):
        raise ValueError("checkpoint identity mismatch")
    model, opt = init(seed,track)
    model.load_state_dict(ckpt["weights"], strict=True)
    opt.load_state_dict(ckpt["optimizer"])
    assert len(opt.state)==len(list(model.parameters()))
    for p, slots in opt.state.items():
        assert slots["step"].item()==mid
        for key in ("exp_avg","exp_avg_sq"):
            assert slots[key].shape==p.shape and torch.isfinite(slots[key]).all()
    torch.set_rng_state(ckpt["rng"])
    return model,opt


def norms(values):
    totals = {}
    for name,tensor in values.items():
        key = ".".join(name.split(".")[:2]) if name.startswith("layers.") else name.split(".")[0]
        totals[key] = totals.get(key,0.) + float(tensor.detach().double().square().sum())
    return {k:math.sqrt(v) for k,v in totals.items()}


def step(model, opt, index):
    ids = list(range(4*index,4*index+4))
    tensors = batch(ids, left=model.track=="left")
    count = int((tensors[1] != -100).sum())
    assert count == PLAN["windows"][index]
    rate = 2e-4*(index+1)/100
    for g in opt.param_groups:
        g["lr"] = rate*(.1 if g["role"]=="word" and model.track=="input-lr" else 1.)
    opt.zero_grad(set_to_none=True)
    hooks = {}
    nll = objective(model,tensors,hooks)
    loss = nll / count
    assert torch.isfinite(loss)
    loss.backward()
    stats = {}
    if model.track=="egs":
        incoming,scaled = hooks["incoming"], hooks["scaled"]
        assert torch.equal(scaled, incoming*.1)
        stats = dict(incoming=incoming.norm().item(), scaled=scaled.norm().item())
    before = {k:p.detach().clone() for k,p in model.named_parameters()}
    grads = {k:p.grad for k,p in model.named_parameters()}
    raw = norms(grads)
    norm = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True, foreach=False))
    clipped = norms(grads)
    assert math.sqrt(sum(x*x for x in clipped.values())) < 1.000002
    opt.step()
    change = norms({k:p.detach()-before[k] for k,p in model.named_parameters()})
    assert all(math.isfinite(x) for x in change.values()) and change["word"]>0
    assert all(torch.isfinite(slots[key]).all() for slots in opt.state.values() for key in ("exp_avg","exp_avg_sq"))
    return dict(window=index+1,ids=ids,D=count,total=sum(PLAN["windows"][:index+1]),nll_sum=nll.item(),
                mean=loss.item(),lr={g["role"]:g["lr"] for g in opt.param_groups},
                alpha=.1 if model.track=="egs" else 1.,hooks=stats,grad=raw,global_norm=norm,
                clip=min(1.,1./(norm+1e-6)),clipped=clipped,update=change,finite=True)


def continuous(work):
    results = {}
    for seed in PLAN["seeds"]:
        runs = {}
        for track in PLAN["tracks"]:
            model,opt = init(seed,track)
            initial = fingerprint(model.state_dict())
            audit = leakage(model) if track in ("shuffle","egs") else None
            rows = []
            for i in range(8):
                rows.append(step(model,opt,i))
                if i+1==PLAN["resume_after"]:
                    original = state(model,opt,seed,i+1)
                    saved = fingerprint(original)
                    path = work/f"{seed}-{track}.pt"
                    with path.open("xb") as out:
                        torch.save(original,out)
            runs[track] = dict(initial=initial,parameters=sum(p.numel() for p in model.parameters()),
                               leakage=audit,steps=rows,middle=saved,final=fingerprint(state(model,opt,seed,8)))
            print("continuous",seed,track,len(rows),flush=True)
        assert runs["left"]["initial"]==runs["shuffle"]["initial"]
        assert len({runs[k]["initial"] for k in ("baseline","input-lr","egs")})==1
        a,b,c = [runs[k]["steps"][0] for k in ("baseline","egs","input-lr")]
        assert a["mean"]==b["mean"]==c["mean"] and a["grad"]==c["grad"]
        assert all(a["grad"][k]==b["grad"][k] for k in a["grad"] if k!="word")
        assert abs(b["grad"]["word"]/a["grad"]["word"]-.1) < 1e-6
        results[str(seed)] = runs
    return results


def check_saved(work):
    output = {}
    for seed in PLAN["seeds"]:
        for track in PLAN["tracks"]:
            checkpoint = torch.load(work/f"{seed}-{track}.pt", map_location="cpu", weights_only=True)
            mid = PLAN["resume_after"]
            model, opt = restore(checkpoint,seed,track)
            saved = fingerprint(state(model,opt,seed,mid))
            assert saved == fingerprint(checkpoint)
            rows = [step(model,opt,i) for i in range(mid,8)]
            output[f"{seed}-{track}"] = dict(middle=saved, steps=rows, final=fingerprint(state(model,opt,seed,8)))
    with (work/"resumed.json").open("x",encoding="utf8") as f:
        json.dump(output,f,allow_nan=False)


def train():
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        results = continuous(work)
        command = ("import sys; sys.path.insert(0,sys.argv[1]); "
                   "from short_train import setup,check_saved,Path; setup(); check_saved(Path(sys.argv[2]))")
        subprocess.run([sys.executable,"-I","-B","-X","utf8","-c",command,str(HERE),str(work)], check=True)
        checked = json.loads((work/"resumed.json").read_bytes())
        for seed,runs in results.items():
            for track,run in runs.items():
                other = checked[f"{seed}-{track}"]
                assert run["steps"][PLAN["resume_after"]:] == other["steps"]
                assert all(run[key] == other[key] for key in ("middle","final"))
                run["resume"] = dict(repeated_windows=len(other["steps"]), identical=True)
        return dict(plan=PLAN_ID,code=CODE,torch=str(torch.__version__),python=platform.python_version(),
                    device="cpu",dtype="float32",threads=1, runs=results,
                    scope="Original UTF-8 fixtures. Eight warmup windows. No held-out score or full model claim.")


if __name__=="__main__":
    setup()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args=parser.parse_args()
    if args.out.exists():
        parser.error("Use a new output file")
    result=train()
    with args.out.open("xb") as f:
        f.write((json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+"\n").encode())
    print("All checkpoint continuations matched",flush=True)
