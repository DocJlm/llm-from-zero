"""Run Lab72's numerical entry points in a second CPU runtime and compare both ranks to its Linux records."""
import argparse
from datetime import timedelta
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory

import torch
import torch.distributed as dist
import torch.multiprocessing as mp

from part17_reader_zip import HERE,ROOT,digest,read,write

LAB=ROOT/"labs/72-data-parallel-training"
HISTORY=LAB/"results/reference-linux-v1"
sys.path.insert(0,str(LAB))
import model
import run_lab as original


def rank_case(rank,work,store):
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.manual_seed(72+rank)
    dist.init_process_group("gloo",init_method=store,rank=rank,world_size=2,timeout=timedelta(seconds=60))
    try:
        cfg=original.config()
        state=original.new_progress(f"rank-{rank}")
        for case in cfg["cases"]:
            original.run_rank_case(torch,model,cfg,case,rank,state,lambda:None,work)
    finally:
        dist.destroy_process_group()


def check_fields(cfg,a,b):
    errors={}
    for key in ("gradients","updated_parameters"):
        left=original.flat_snapshot(a[key],cfg)
        right=original.flat_snapshot(b[key],cfg)
        for actual,reference in zip(left,right,strict=True):
            original.near(actual,reference,cfg,key)
        errors[key]=max(abs(x-y) for x,y in zip(left,right,strict=True))
    return errors


def run(work):
    assert torch.__version__=="2.7.1+cpu" and torch.version.cuda is None
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.manual_seed(72)
    work.mkdir(parents=True,exist_ok=False)
    cfg=original.config()
    assert read(HISTORY/"config.json")==cfg
    state=original.new_progress("reference")
    for case in cfg["cases"]:
        original.run_reference(torch,model,cfg,case,state,lambda:None,work)
    with TemporaryDirectory() as tmp:
        mp.spawn(rank_case,args=(work,(Path(tmp)/"store").as_uri()),nprocs=2,join=True)
    rows=[]
    for case in cfg["cases"]:
        caseid=case["id"]
        ref_name=f"reference-{caseid}.json"
        ref=read(work/ref_name)
        ref_diff=check_fields(cfg,ref,read(HISTORY/ref_name))
        for rank in (0,1):
            name=f"rank-{rank}-{caseid}.json"
            candidate,old=read(work/name),read(HISTORY/name)
            assert candidate["status"]=="complete" and candidate["checkpoint"]["completed_updates"]==1
            assert candidate["initial_after_ddp"]==ref["initial_before_ddp"]
            assert (candidate["initial_before_ddp"]!=candidate["initial_after_ddp"])==bool(rank)
            assert [r["no_sync"] for r in candidate["microbatches"]]==[True,False]
            assert candidate["local_targets"]==old["local_targets"] and candidate["global_targets"]==case["global_valid_targets"]
            rows.append(dict(case=caseid,rank=rank,local_targets=candidate["local_targets"],global_targets=candidate["global_targets"],
                full_reference_vs_historical=ref_diff,rank_vs_full_reference=check_fields(cfg,candidate,ref),
                rank_vs_historical_rank=check_fields(cfg,candidate,old),coordinates_per_field=54,
                local_sha256=digest(work/name),linux_sha256=digest(HISTORY/name)))
    return dict(python=platform.python_version(),system=platform.system(),torch=torch.__version__,backend="gloo",
                reference_seed=72,rank_seeds=[72,73],local_file_sha256={p.name:digest(p) for p in sorted(work.glob("*.json"))},
                source={n:digest(LAB/n) for n in ("config.json","model.py","run_lab.py")},
                cases=rows,scope="Original Lab72 numerical functions and frozen input. Separate runtime comparison; no change to the pinned 2.8 generator, no resumed training or hardware timing.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work",type=Path,help="New directory for full numerical records.")
    args=parser.parse_args()
    result=run(args.work.resolve())
    write(HERE/"lab72-cross-runtime-20261211.json",result)
    print([(r["case"],r["rank"],r["rank_vs_historical_rank"]) for r in result["cases"]])
