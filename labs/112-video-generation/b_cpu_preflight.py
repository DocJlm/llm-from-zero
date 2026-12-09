"""Measure bounded CPU diagnostics without changing the family-v2 training or sampling rules."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import statistics
import sys
import time
import traceback

START=time.perf_counter()
import numpy as np
import torch
import b_flow_experiment_v1 as flow

LAB=Path(__file__).resolve().parent
ROOT=LAB.parents[1]
sys.path.append(str(ROOT/"labs/110-diffusion-transformer"))
import d_cpu_environment as cpu


def seconds():
    return time.perf_counter()-START


def measure(architecture,out,cfg,data,rows):
    start=seconds()
    model=flow.make_model(cfg,architecture,11)
    opt=flow.optimizer_for(model,cfg)
    rng=torch.Generator().manual_seed(200011)
    info=dict(parameters=sum(p.numel() for p in model.parameters()),initialization=seconds()-start)
    times=[]
    with (out/(architecture+"-steps.jsonl")).open("x",encoding="utf8",newline="\n") as stream:
        for i in range(12):
            tick=seconds()
            batch=flow.train_rows(rows,i,11,cfg)
            result=flow.update(model,opt,batch,data,cfg,rng,2,"cpu")
            times.append(seconds()-tick)
            stream.write(json.dumps(dict(step=i+1,seconds=times[-1],sample_ids=[r["id"] for r in batch],**result),
                                    allow_nan=False)+"\n")
            stream.flush()
    path=out/(architecture+"-step12.pt")
    info["checkpoint"]=flow.save_state(path,model,opt,rng,12,11,architecture,cfg)
    state=flow.read_state(path,cfg)
    restored,_,_=flow.restore(state,cfg,"cpu")
    assert all(torch.equal(x,state["model"][k]) for k,x in restored.state_dict().items())
    sample_times=[]
    samples=[]
    subset=[r for r in rows if r["split"]=="validation"]
    for row in subset[:2]:
        for seed in cfg['evaluation_seeds']:
            tick=seconds()
            pixels,extra=flow.generate(restored,row,data,seed,32)
            sample_times.append(seconds()-tick)
            tick=seconds()
            name=f"{architecture}-{row['id']}-{seed}.npy"
            with (out/name).open("xb") as f:
                np.save(f,pixels,allow_pickle=False)
            reread=np.load(out/name,allow_pickle=False)
            assert np.array_equal(pixels,reread)
            metrics=flow.measure(reread,row,data)
            assert metrics["first_frame_exact"]
            elapsed=seconds()-tick
            samples.append(dict(id=row["id"],sample_seed=seed,file=name,sha256=flow.digest(out/name),
                                sample_seconds=sample_times[-1],save_read_score_seconds=elapsed,**extra,metrics=metrics))
    flow.write_json(out/(architecture+"-samples.json"),samples)
    train=statistics.median(times[2:])
    sample=statistics.median(sample_times[1:])
    io_time=statistics.median(r["save_read_score_seconds"] for r in samples)
    info.update(update_count=len(times),warmup_updates=2,measured_update_seconds=times[2:],
                median_update=train,first_sample_seconds=sample_times[0],median_next_7=sample,
                median_round_trip=io_time,measured_samples=len(samples),calls=32*len(samples),
                storage_per_clip=(out/name).stat().st_size,memory_after=cpu.memory(),
                estimate_one_seed_seconds=2000*train+(10*160+4*(160+80))*(sample+io_time))
    return info


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--wheels",type=Path,required=True)
    args=parser.parse_args()
    if not __debug__:
        raise RuntimeError("Enable assertions")
    out=args.out
    out.mkdir(parents=True,exist_ok=False)
    status=dict(scope="Separate cold initialization, 12 updates and 8 validation samples per model. No model selection.",
                started_after_imports=datetime.now(timezone.utc).isoformat(),imports_seconds=seconds(),
                status="running",models={},device="cpu",disk_before=shutil.disk_usage(out).free)
    try:
        status["config"]=cpu.configure()
        status["environment"]=cpu.environment(args.wheels)
        status["memory_before"]=cpu.memory()
        cfg,data,rows=flow.setup()
        status["protocol"]=flow.protocol_identity(cfg)
        status["source_sha256"]=flow.digest(__file__)
        for r in rows:
            flow.pixel_clip(r,data)
        for arch in ("independent","coupled"):
            info=measure(arch,out,cfg,data,rows)
            status["models"][arch]=info
            print(arch,info["median_update"],info["median_next_7"],info["estimate_one_seed_seconds"],flush=True)
        status["estimate_six_train_and_evaluate_seconds"]=sum(3*r["estimate_one_seed_seconds"] for r in status["models"].values())
        status["estimate_scope"]="Six runs of 2000 updates, 60 validation grids, two held-out splits and four modes. Excludes startup and backup."
        status["status"]="completed"
    except Exception:
        status.update(status="failed",error=traceback.format_exc())
        raise
    finally:
        status["elapsed"]=seconds()
        flow.write_json(out/"report.json",status)


if __name__=="__main__":
    main()
