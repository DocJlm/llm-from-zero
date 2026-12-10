"""Compare measured stages to the storage contract and the numerical CPU reference."""
import argparse
from pathlib import Path
import platform
import subprocess

from part17_reader_zip import HERE,ROOT,digest,read,write

LAB=ROOT/"labs/72-data-parallel-training"


def validate(report):
    device=report["device"]
    count=report["world_size"]
    case=report["case"]
    adam=report["optimizer"]=="adamw"
    totals=[6 if case=="A" else 5] if count==1 else ([5,1] if case=="A" else [5,0])
    assert len(report["ranks"])==count and report["world_size"] in (1,2)
    for rank,row in enumerate(report["ranks"]):
        assert row["rank"]==rank and row["local_targets"]==totals[rank] and row["global_targets"]==sum(totals)
        assert len(row["gradients"])==len(row["updated"])==54
        assert row["max_gradient_error"]<1e-12 and row["max_update_error"]<1e-12
        stages=["baseline","weights","optimizer_created","forward_1","backward_1"]
        if count==2:
            stages+=["forward_2","backward_2"]
        assert [s["stage"] for s in row["stages"]]==stages+["updated"]
        gradient_live=False
        previous_peak=(0,0)
        for s in row["stages"]:
            if s["stage"].startswith("backward"):
                gradient_live=True
            weights=432 if s["stage"]!="baseline" else 0
            assert s["weights"][device]==weights==sum(s["weights"].values())
            assert s["gradients"][device]==432*gradient_live==sum(s["gradients"].values())
            expected=dict(cpu=0,cuda=0)
            if adam and s["stage"]=="updated":
                expected[device]=864
                expected["cpu"]+=12
            assert s["optimizer"]==expected
            counter=s["cuda_allocator"]
            if device=="cpu":
                assert counter is None
            else:
                assert 0<=counter["allocated"]<=counter["reserved"]<=counter["peak_reserved"]
                assert counter["allocated"]<=counter["peak_allocated"]<=counter["peak_reserved"]
                peak=(counter["peak_allocated"],counter["peak_reserved"])
                assert all(x<=y for x,y in zip(previous_peak,peak,strict=True))
                previous_peak=peak
                if s["stage"]=="weights" and report["allocator_backend"]=="native":
                    assert {n:b["requested"] for n,b in s["weight_blocks"].items()}=={
                        "embedding.weight":192,"head.weight":192,"head.bias":48}
                    assert all(b["block_bytes"]>=b["requested"] for b in s["weight_blocks"].values())


def compare(d1,d2,field):
    return max(abs(a-b) for a,b in zip(d1[field],d2[field],strict=True))


def audit(folder):
    rows=[]
    for device,dirname,ranks in (("cpu","cpu-b",(1,2)),("cuda","gpu-b",(1,))):
        for count in ranks:
            for opt in ("sgd","adamw"):
                for case in ("A","B"):
                    filename=f"{count}-{opt}-{case}.json"
                    file=folder/dirname/filename
                    data=read(file)
                    assert (data["device"],data["world_size"],data["optimizer"],data["case"])==(device,count,opt,case)
                    validate(data)
                    ref=read(folder/"cpu-b"/f"1-{opt}-{case}.json")["ranks"][0]
                    for r in data["ranks"]:
                        eg,ep=(compare(r,ref,k) for k in ("gradients","updated"))
                        assert max(eg,ep)<1e-12
                        r["vs_cpu_full"]=dict(max_gradient_difference=eg,max_update_difference=ep)
                    rows.append(dict(raw_sha256=digest(file),**data))
    smi=subprocess.check_output(["nvidia-smi","--query-gpu=name,driver_version,memory.total,compute_cap","--format=csv,noheader"],encoding="utf8").splitlines()
    limits=read(folder/"limits.json")
    assert limits["two_gpu_report_created"] is False and limits["existing_output_preserved"] is True
    assert "needs 2 visible CUDA device(s); found 1" in limits["two_gpu_error"]
    return dict(system=platform.system(),visible_devices=smi,availability_check=limits,inputs={n:digest(LAB/n) for n in
                ("config.json","model.py","memory_probe.py","results/reference-linux-v1/reference-A_unequal_targets.json",
                 "results/reference-linux-v1/reference-B_empty_rank.json")},process_runs=len(rows),runs=rows,
                scope="One update per fresh process launch. Single GPU measured. Two-GPU NCCL path supplied as a design; no two-GPU run.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("work",type=Path)
    args=p.parse_args()
    result=audit(args.work)
    write(HERE/"update-memory-measured.json",result)
    print(result["visible_devices"],result["process_runs"])
