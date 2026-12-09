"""Check every permutation, update, optimizer clock and random stream. Compare two new-process replays."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
BASE=HERE/"part16-lab112"
sys.path.insert(0,str(HERE.parents[1]/"labs/112-video-generation"))
import b_cpu_train as driver
from b_cpu_train import read,sha,torch


def records(path):
    return [json.loads(line) for line in (path/"steps.jsonl").read_bytes().splitlines()]


def exact(x,y):
    assert type(x)==type(y)
    if isinstance(x,torch.Tensor):
        assert x.dtype==y.dtype and x.shape==y.shape and x.contiguous().numpy().tobytes()==y.contiguous().numpy().tobytes()
        return x.numel()
    if isinstance(x,dict):
        assert x.keys()==y.keys()
        return sum(exact(x[k],y[k]) for k in x)
    if isinstance(x,(tuple,list)):
        return sum(exact(a,b) for a,b in zip(x,y,strict=True))
    assert x==y
    return 0


def rejection(path,cfg,identity,arch):
    results={}
    for mode in ("missing_part","wrong_sha","changed_micro","wrong_step","wrong_arch","wrong_seed","adam_clock"):
        with TemporaryDirectory(prefix="video-check-") as tmp:
            copy=Path(tmp)/path.name
            meta=read(path.with_suffix(".json"))
            raw=path.read_bytes()
            if mode=="changed_micro":
                meta["identity"]["micro_batch"]=4
            if mode=="wrong_step":
                meta["step"]=201
            if mode=="adam_clock":
                state=torch.load(path,map_location="cpu",weights_only=True)
                next(iter(state["optimizer"]["state"].values()))["step"].zero_()
                torch.save(state,copy)
                meta["sha256"]=sha(copy)
            elif mode!="missing_part":
                copy.write_bytes(raw)
            copy.with_suffix(".pt.sha256").write_text(meta["sha256"] if mode!="wrong_sha" else "0"*64,encoding="ascii")
            copy.with_suffix(".json").write_text(json.dumps(meta),encoding="utf8")
            try:
                wrong="coupled" if arch=="independent" else "independent"
                driver.verify_state(copy,cfg,identity,wrong if mode=="wrong_arch" else arch,
                                    29 if mode=="wrong_seed" else 11,200)
            except (FileNotFoundError,ValueError,AssertionError) as e:
                results[mode]=type(e).__name__
            else:
                raise AssertionError("Accepted "+mode)
    return results


def main():
    cfg,data,rows,identity=driver.bind(BASE/"pilot-v1")
    train=[r["id"] for r in rows if r["split"]=="train"]
    report=dict(training={},restored={},steps=0,matched_rnd_states=0,replayed=0,rejected=0,
                scope="Independent reconstruction of sample order and CPU generator. Replays only seed 11 steps 201 through 400.")
    assert len(set(train))==len(train)==160
    for seed in (11,29,47):
        expected=[]
        for epoch in range(100):
            gen=torch.Generator().manual_seed(100000+seed+epoch)
            order=torch.randperm(160,generator=gen).tolist()
            expected.extend([[train[j] for j in order[i:i+8]] for i in range(0,160,8)])
        rng=torch.Generator().manual_seed(200000+seed)
        snapshots={}
        for step in range(1,2001):
            torch.randn((8,8,3,64,64),generator=rng)
            torch.rand(8,generator=rng)
            torch.rand((8,2),generator=rng)
            if not step%200:
                snapshots[step]=rng.get_state().clone()
        for arch in driver.ARCHS:
            name=f"{arch}-{seed}"
            root=BASE/"training-v1"/name
            run=read(root/"report.json")
            assert run["identity"]==identity and run["status"]=="completed" and run["parent"] is None
            assert read(root/"COMMITTED.json")==dict(architecture=arch,seed=seed,report=sha(root/"report.json"),step=2000)
            assert run["updates"]==2000 and run["videos"]==16000 and run["future_frames"]==128000
            assert sha(root/"steps.jsonl")==run["steps_sha256"]
            logs=records(root)
            assert len(logs)==2000
            for i,(log,batch) in enumerate(zip(logs,expected,strict=True),1):
                assert log["step"]==i and log["sample_ids"]==batch and log["samples"]==8 and log["future_frames"]==64
                assert 0<=log["loss"]<float("inf") and 0<=log["pre_clip_grad_norm"]<float("inf") and log["seconds"]>0
            assert [p["step"] for p in run["checkpoints"]]==list(snapshots)
            for rec in run["checkpoints"]:
                path=root/rec["file"]
                assert sha(path)==rec["sha256"] and sha(path.with_suffix(".json"))==rec["metadata"]
                state=driver.verify_state(path,cfg,identity,arch,seed,rec["step"])
                assert sum(p.numel() for p in state["model"].values())==run["parameters"]
                exact(state["generator"],snapshots[rec["step"]])
                report["matched_rnd_states"]+=1
            report["training"][name]=dict(report=sha(root/"report.json"),steps=len(logs),epochs=100,checkpoints=10,
                mean_first_20=sum(r["loss"] for r in logs[:20])/20,mean_last_20=sum(r["loss"] for r in logs[-20:])/20)
            report["steps"]+=len(logs)
            if seed==11:
                replay=BASE/"resume-v1"/name
                resumed=read(replay/"report.json")
                assert read(replay/"COMMITTED.json")["report"]==sha(replay/"report.json")
                assert resumed["parent"]["sha256"]==sha(root/"step-000200.pt") and resumed["updates"]==200
                assert resumed["steps_sha256"]==sha(replay/"steps.jsonl")
                for a,b in zip(logs[200:400],records(replay),strict=True):
                    del a["seconds"],b["seconds"]
                    assert a==b
                both=[driver.verify_state(p/"step-000400.pt",cfg,identity,arch,11,400) for p in (root,replay)]
                matched=exact(*both)
                failures=rejection(root/"step-000200.pt",cfg,identity,arch)
                report["restored"][arch]=dict(start=200,stop=400,matching_rows=200,matched_elements=matched,
                                              rejected=failures,replay=sha(replay/"report.json"))
                report["replayed"]+=200
                report["rejected"]+=len(failures)
            print(name,flush=True)
    assert report["steps"]==12000 and report["matched_rnd_states"]==60 and report["replayed"]==400 and report["rejected"]==14
    (HERE/"part16-lab112-training.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print({k:v for k,v in report.items() if k not in ("training","restored")})


if __name__=="__main__":
    main()
