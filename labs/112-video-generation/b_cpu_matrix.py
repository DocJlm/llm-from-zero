"""Run frozen validation candidates, lock all six choices, then score held-out splits."""
import argparse
from hashlib import sha256
from fractions import Fraction
import io
import json
from pathlib import Path
import time
import traceback
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import b_cpu_train as train
from b_cpu_train import read,save,sha,flow,resource,now,np

RUNS=[f"{a}-{s}" for a in train.ARCHS for s in train.SEEDS]
CHECKPOINTS=tuple(range(200,2001,200))
MODES=("joint","frame-only","motion-only","shuffled")
HELD={"test":40,"test_speed_ood":20}
RULE="Maximize success among 160. Tie by minimum absolute horizontal error per valid future frame (none last), then earlier step."
SOURCE=Path(__file__).resolve()


def check_training(root,name,identity):
    tr=root/"training-v1"/name
    arch,seed=name.split("-")
    marker=read(tr/"COMMITTED.json")
    assert marker==dict(report=sha(tr/"report.json"),step=2000,seed=int(seed),architecture=arch)
    meta=read(tr/"report.json")
    assert meta["status"]=="completed" and meta["identity"]==identity and meta["updates"]==2000
    assert meta["steps_sha256"]==sha(tr/"steps.jsonl")
    assert [s["step"] for s in meta["checkpoints"]]==list(CHECKPOINTS)
    for record in meta["checkpoints"]:
        path=tr/record["file"]
        assert sha(path)==record["sha256"] and sha(path.with_suffix(".json"))==record["metadata"]
    return marker


def protocol(root):
    return dict(selection=RULE,architectures=list(train.ARCHS),seeds=list(train.SEEDS),sample_seeds=[101,103,107,109],
                held_modes=list(MODES),held_counts=HELD,checkpoints=list(CHECKPOINTS),model_calls_per_clip=32,
                sample_batch=1,source=sha(SOURCE),pilot=sha(root/"pilot-v1/report.json"),
                evaluation="RGB uint8. All requested counted. No FVD, no natural video claims.")


def verify(root,name,step,split,mode):
    key=f"step-{step:06}" if split=="validation" else split+"--"+mode
    directory=root/("validation-v1" if split=="validation" else "held-v1")/name/key
    marker=read(directory/"COMMITTED.json")
    assert marker["report"]==sha(directory/"report.json")
    meta=read(directory/"report.json")
    assert meta["status"]=="completed" and meta["protocol"]==protocol(root)
    assert (meta["run"],meta["step"],meta["split"],meta["mode"])==(name,step,split,mode)
    assert meta["checkpoint"]==sha(root/"training-v1"/name/f"step-{step:06}.pt")
    assert meta["archive"]==sha(directory/"clips.zip") and meta["log"]==sha(directory/"records.jsonl")
    return directory,meta


def summarize(records):
    s=flow.summarize(records)
    good=[r["metrics"] for r in records if r["status"]=="ok"]
    s.update(successful=sum(m["task_success"] for m in good),
             direction_correct=sum(m["direction_correct"] for m in good),
             complete=sum(m["complete_detection"] for m in good),
             horizontal_sum=sum(m["horizontal_error_sum"] for m in good),
             vertical_sum=sum(m["vertical_error_sum"] for m in good))
    return s


def order(summary,step):
    valid=summary["valid_future_frames"]
    return (-summary["successful"],not bool(valid),
            Fraction(summary["horizontal_sum"],valid) if valid else Fraction(0),step)


def select(root,identity):
    dest=root/"selection-v1"
    dest.mkdir(exist_ok=False)
    lock=dict(protocol=protocol(root),choices={},created=now(),split="validation")
    for name in RUNS:
        marker=check_training(root,name,identity)
        candidates=[]
        for step in CHECKPOINTS:
            path,report=verify(root,name,step,"validation","joint")
            assert report["training"]==marker and report["selection"] is None
            rows=[json.loads(s) for s in (path/"records.jsonl").read_bytes().splitlines()]
            summary=summarize(rows)
            assert summary==report["summary"] and summary["requested"]==160 and not summary["failed"]
            candidates.append(dict(step=step,report=sha(path/"report.json"),checkpoint=report["checkpoint"],summary=summary))
        winner=min(candidates,key=lambda r:order(r["summary"],r["step"]))
        lock["choices"][name]=dict(training=marker,step=winner["step"],checkpoint=winner["checkpoint"],
                                   validation=winner["report"],candidates=candidates)
    save(dest/"selection.json",lock)
    save(dest/"COMMITTED.json",dict(selection=sha(dest/"selection.json")))
    print({k:v["step"] for k,v in lock["choices"].items()})


def locked(root,name,marker):
    path=root/"selection-v1/selection.json"
    selection=sha(path)
    assert read(path.with_name("COMMITTED.json"))==dict(selection=selection)
    data=read(path)
    assert set(data["choices"])==set(RUNS) and data["split"]=="validation" and data["protocol"]==protocol(root)
    choice=data["choices"][name]
    assert choice["training"]==marker
    winner=min(choice["candidates"],key=lambda r:order(r["summary"],r["step"]))
    assert winner["step"]==choice["step"] and winner["report"]==choice["validation"]
    directory,report=verify(root,name,choice["step"],"validation","joint")
    assert sha(directory/"report.json")==winner["report"] and report["checkpoint"]==choice["checkpoint"]
    return choice["step"],selection


def model_for(root,name,step,cfg,identity):
    arch,seed=name.split("-")
    p=root/"training-v1"/name/f"step-{step:06}.pt"
    state=train.verify_state(p,cfg,identity,arch,int(seed),step)
    model=flow.make_model(cfg,arch,int(seed))
    model.load_state_dict(state["model"],strict=True)
    model.eval()
    return model,sha(p)


def generate_task(root,name,model,step,checkpoint,marker,selection,cfg,data,rows,split,mode):
    val=split=="validation"
    if val:
        assert mode=="joint" and selection is None
    else:
        assert split in HELD and mode in MODES and selection
    key=f"step-{step:06}" if val else split+"--"+mode
    dest=root/("validation-v1" if val else "held-v1")/name/key
    dest.mkdir(parents=True,exist_ok=False)
    start=time.perf_counter()
    info=dict(run=name,started=now(),status="running",protocol=protocol(root),training=marker,selection=selection,
              step=step,checkpoint=checkpoint,mode=mode,split=split,actual_calls=0,expected=(40 if val else HELD[split])*4)
    def count(module,args):
        info["actual_calls"]+=1
    handle=model.register_forward_pre_hook(count)
    try:
        info["before"]=resource(dest)
        subset=[r for r in rows if r["split"]==split]
        assert len(subset)*4==info["expected"]
        requested=[(r["id"],s) for r in subset for s in cfg["evaluation_seeds"]]
        assert len(set(requested))==len(requested)
        archive=dest/"clips.zip"
        log=dest/"records.jsonl"
        records=[]
        with ZipFile(archive,"x") as z,log.open("x",encoding="utf8",newline="\n") as f:
            for i,row in enumerate(subset):
                other=subset[(i+1)%len(subset)]
                replacement=[other["direction"],other["speed_pixels_per_frame"]/2]
                assert row["direction"]!=other["direction"]
                for seed in cfg["evaluation_seeds"]:
                    tick=time.perf_counter()
                    count_before=info["actual_calls"]
                    rec=dict(run=name,step=step,id=row["id"],group_id=row["group_id"],family_id=row["family_id"],
                         split=split,mode=mode,seed=seed,status="failed",condition=row["condition"],
                         rotated_from=other["id"] if mode=="shuffled" else None,
                         visible_motion=None if mode=="frame-only" else other["condition"] if mode=="shuffled" else row["condition"])
                    try:
                        pixels,extra=flow.generate(model,row,data,seed,cfg["sample_steps"],mode,replacement)
                        rec.update(sample_seconds=time.perf_counter()-tick,**extra)
                        assert info["actual_calls"]-count_before==32
                        buf=io.BytesIO()
                        np.save(buf,pixels,allow_pickle=False)
                        raw=buf.getvalue()
                        member=f"{row['id']}__seed{seed}.npy"
                        z.writestr(ZipInfo(member,(2026,12,9,0,0,0)),raw,compress_type=ZIP_DEFLATED,compresslevel=1)
                        metrics=flow.measure(np.load(io.BytesIO(raw),allow_pickle=False),row,data)
                        assert metrics["first_frame_exact"]
                        rec.update(file=member,sha256=sha256(raw).hexdigest(),status="ok",metrics=metrics)
                    except Exception:
                        rec["error"]=traceback.format_exc()
                    rec.update(calls=info["actual_calls"]-count_before,seconds=time.perf_counter()-tick)
                    records.append(rec)
                    f.write(json.dumps(rec,allow_nan=False,separators=(",",":"))+"\n")
                    f.flush()
                resource(dest)
        assert [(r["id"],r["seed"]) for r in records]==requested
        info.update(summary=summarize(records),archive=sha(archive),log=sha(log))
        with ZipFile(archive) as z:
            ok=[r for r in records if r["status"]=="ok"]
            assert z.namelist()==[r["file"] for r in ok]
            for rec in ok:
                assert sha256(z.read(rec["file"])).hexdigest()==rec["sha256"]
        assert not info["summary"]["failed"] and info["actual_calls"]==32*len(records)
        info.update(status="completed",after=resource(dest))
    except Exception:
        info.update(status="failed",traceback=traceback.format_exc())
        raise
    finally:
        handle.remove()
        info.update(elapsed=time.perf_counter()-start,ended=now())
        save(dest/"report.json",info)
    save(dest/"COMMITTED.json",dict(report=sha(dest/"report.json")))
    print(name,key,info["summary"]["successful"],info["summary"]["valid_future_frames"],round(info["elapsed"],2),flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",required=True,type=Path)
    parser.add_argument("--stage",choices=["validation","select","held"],required=True)
    parser.add_argument("--run",choices=RUNS)
    args=parser.parse_args()
    root=args.root
    cfg,data,rows,identity=train.bind(root/"pilot-v1")
    if args.stage=="select":
        return select(root,identity)
    name=args.run
    if not name:
        parser.error("--run required")
    marker=check_training(root,name,identity)
    if args.stage=="validation":
        if (root/"selection-v1").exists():
            raise FileExistsError("Selection already frozen")
        for step in CHECKPOINTS:
            model,h=model_for(root,name,step,cfg,identity)
            generate_task(root,name,model,step,h,marker,None,cfg,data,rows,"validation","joint")
    else:
        step,selection=locked(root,name,marker)
        model,h=model_for(root,name,step,cfg,identity)
        for split in HELD:
            for mode in MODES:
                generate_task(root,name,model,step,h,marker,selection,cfg,data,rows,split,mode)


if __name__=="__main__":
    main()
