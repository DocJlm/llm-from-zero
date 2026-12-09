"""Recompute per-window work/throughput and verify the three D05 repeats independently."""
import argparse
import csv
from importlib import import_module
import json
import math
from pathlib import Path
from statistics import median

import torch

audit=import_module("part16-lab110-d03-audit")
read=audit.read
digest=audit.file_sha
LAB=audit.LAB
BASE=audit.BASE
HERE=BASE.parent
ROOT=HERE.parents[1]


def verify_job(job,expected):
    root=BASE/"d05-v2"/job["id"]
    manifest=read(root/"manifest.json")
    assert set(manifest)=={p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and p.name!="manifest.json"}
    assert all((root/n).stat().st_size==r["bytes"] and digest(root/n)==r["sha256"] for n,r in manifest.items())
    info=read(root/"identity.json")
    parent=BASE/"d03-v2"/job["depends_on"][0]
    assert info["training"]==read(parent/"identity.json")
    assert info["job"]==job==read(root/"plan.json")["job"] and info["source"]==digest(LAB/"d_cpu_profile.py")
    assert info["audit_sha256"]==digest(HERE/"part16-lab110-d03-audit.json")
    assert info["d03_sha256"]==digest(parent/"manifest.json")
    prior=[json.loads(line) for line in (parent/"continuous/rank0.jsonl").read_bytes().splitlines()]
    state=samples=first=None
    measurements=[]
    profile=info["training"]["environment"]["profile"]
    domain="AE" if job["model"]=="AE" else ("PIX" if job["model"].endswith("PIX") else "LAT")
    batches,rng=expected[domain]
    for k in (1,2,3):
        path=root/f"repeat-{k}"
        data=read(path/"timings.json")
        assert data["repeat"]==k
        rss=read(path/"resources.json")
        events=[json.loads(line) for line in (path/"rank0.jsonl").read_bytes().splitlines()]
        assert len(events)==60 and [e["step"] for e in events]==list(range(1,61))
        values=[]
        for e,plan in zip(events,batches,strict=True):
            n=e["step"]
            assert e["batch"]==plan and e["updates"]==n and e["valid"]==24
            assert (e["epoch"],e["cursor"])==divmod(n*24,288)
            assert not e["missing"] and e["micro"]==profile["microbatch"] and e["optimizer_updated"]
            assert e["ema_updated"]==(domain!="AE") and e["scaler"] is None
            assert e["transfer_ns"] is None and e["input_ns"]>0 and e["training_ns"]>0
            assert math.isfinite(float.fromhex(e["preclip_hex"]))
            losses=list(map(float.fromhex,e["per_sample_hex"]))
            assert len(losses)==24 and all(math.isfinite(v) for v in losses)
            assert (math.fsum(losses)/24).hex()==e["loss_hex"]
            if n<=20:
                ref=prior[n-1]
                assert e["per_sample_hex"]==ref["individual_losses_hex"] and e["preclip_hex"]==ref["preclip_hex"]
            values.append({key:v for key,v in e.items() if not key.endswith("_ns")})
        for group,items in (("warmup",events[:10]),("measured",events[10:])):
            totals=data[group]
            assert totals["updates"]==len(items) and totals["presentations"]==24*len(items)
            assert all(totals[key]==sum(e[key] for e in items) for key in ("input_ns","training_ns"))
            assert totals["wall_ns"]>=totals["input_ns"]+totals["training_ns"]
            assert math.isclose(totals["samples_per_second"],24*len(items)/(totals["wall_ns"]/1e9),rel_tol=1e-13)
        assert len(rss["samples"])==64
        for sample in rss["samples"]:
            assert sample["sampled_sum_bytes"]==sum(v for n,v in sample.items() if n.endswith("_working_set_bytes"))
            assert sample["available_system_bytes"]>0 and sample["process_peak_bytes"]>=sample["rank0_working_set_bytes"]
        assert rss["sampled_combined_peak_bytes"]==max(s["sampled_sum_bytes"] for s in rss["samples"])
        assert rss["process_peak_bytes"]==max(s["process_peak_bytes"] for s in rss["samples"])
        assert rss["steady_sample_peak_bytes"]==max(s["rank0_working_set_bytes"] for s in rss["samples"] if s["stage"] in {f"step-{i}" for i in range(11,61)})
        assert rss["gpu_allocated"] is None and rss["gpu_reserved"] is None
        commit=read(path/"checkpoint/COMMITTED.json")
        assert commit["identity"]==digest(root/"identity.json") and commit["step"]==60
        rank,=commit["ranks"]
        checkpoint=path/"checkpoint/rank0.pt"
        assert rank["step"]==60 and rank["sha256"]==digest(checkpoint)
        actual=torch.load(checkpoint,map_location="cpu",weights_only=True)
        assert actual["completed"]==actual["attempts"]==60 and actual["identity"]==commit["identity"]
        assert (actual["epoch"],actual["cursor"],actual["pending_microbatches"])==(5,0,0)
        assert all(v["step"].item()==60 for v in actual["optimizer"]["state"].values())
        audit.exact(actual["rng"]["local"],rng[60])
        if k==1:
            state,samples,first=actual,values,data
        else:
            audit.exact(state,actual)
            assert values==samples
            assert all(first[f]==data[f] for f in ("initial_sha256","probe","numerics_sha256","state_sha256"))
        measurements.append(dict(repeat=k,seconds=data["measured"]["wall_ns"]/1e9,
            samples_per_second=data["measured"]["samples_per_second"],rank_peak_bytes=rss["process_peak_bytes"],
            measured_sample_peak_bytes=rss["steady_sample_peak_bytes"],combined_sample_peak_bytes=rss["sampled_combined_peak_bytes"],
            save_seconds=data["commit_ns"]/1e9,validation_seconds=data["validation_ns"]/1e9))
    summary=read(root/"result.json")
    speeds=[r["samples_per_second"] for r in measurements]
    assert speeds==summary["throughputs"] and median(speeds)==summary["median_samples_per_second"]
    assert summary["status"]=="completed" and summary["actual_updates"]==job["optimizer_updates"]==180
    return dict(model=job["model"],environment=job["environment"],manifest_sha256=digest(root/"manifest.json"),
                median_samples_per_second=median(speeds),process_peak_bytes=max(r["rank_peak_bytes"] for r in measurements),
                repeats=measurements)


def run(dest,requested):
    if not __debug__:
        raise RuntimeError("Run without -O")
    torch.set_num_threads(1)
    jobs=[j for j in read(LAB/"d-plan-v1.json")["jobs"] if j["group"]=="D05"
          and j.get("environment") in ("B-cpu-full","B-cpu-accum")]
    assert len(jobs)==32
    inputs={d:audit.expected_inputs(d,60) for d in ("AE","LAT","PIX")}
    checked={}
    for job in jobs:
        if requested and job["id"] not in requested:
            continue
        checked[job["id"]]=verify_job(job,inputs)
        print(job["id"],flush=True)
    assert not requested or set(requested)==checked.keys()
    dest.mkdir(exist_ok=True,parents=True)
    n=len(checked)
    table=dest/"windows.csv"
    with table.open("w",encoding="utf8",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(["job",*next(iter(checked.values()))["repeats"][0].keys()])
        for name,data in checked.items():
            for item in data["repeats"]:
                writer.writerow([name,*item.values()])
    result=dict(scope="Serial CPU FP32. Measurement includes input planning, training, logging and boundary checks. "
                      "Validation and checkpoint I/O separate. Same machine, no GPU or model quality claims.",
                profiles=n,windows=n*3,warmup=n*30,measured=n*150,measured_presentations=n*3600,
                compared_to_d03=n*3*20,table_sha256=digest(table),jobs=checked)
    (dest/"audit.json").write_bytes((json.dumps(result,indent=2,allow_nan=False)+"\n").encode())
    print({k:v for k,v in result.items() if k!="jobs"})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job",action="append")
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    run(args.out,args.job)
