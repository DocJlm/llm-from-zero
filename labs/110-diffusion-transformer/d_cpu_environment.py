"""D01 only. Resolve one CPU environment and test its operators without loading a model."""
import argparse
import ctypes
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import time
import traceback

os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"

import torch
from torch.nn import functional as F

from b_inputs import LAB, ROOT, checked_path, digest, read
from b_probe import environment as package_environment, save, setup, tensor_sha

PROFILES = ("B-cpu-full","B-cpu-accum")


def environment(wheels):
    # platform.processor() can degrade to the architecture name on a busy Windows host.
    # Bind the CPU via fixed fields, excluding volatile clock speed and per-boot details.
    import winreg
    fields = ("Identifier","VendorIdentifier","ProcessorNameString")
    path = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,path) as key:
        cpu = {name:winreg.QueryValueEx(key,name)[0].strip() for name in fields}
    if not all(cpu.values()):
        raise ValueError("Missing CPU identity")
    info = package_environment(wheels)
    info["cpu"] = dict(architecture=platform.machine(),**cpu)
    return info


def now():
    return datetime.now(timezone.utc).isoformat()


def memory():
    # The pinned CPU wheels target Windows x86-64.
    class Process(ctypes.Structure):
        _fields_ = [("cb",ctypes.c_uint32),("faults",ctypes.c_uint32),
                    ("peak",ctypes.c_size_t),("working",ctypes.c_size_t),("remaining",ctypes.c_size_t*6)]
    class Machine(ctypes.Structure):
        _fields_ = [("length",ctypes.c_uint32),("load",ctypes.c_uint32),("total",ctypes.c_uint64),
                    ("available",ctypes.c_uint64),("remaining",ctypes.c_uint64*5)]
    proc,host = Process(),Machine()
    proc.cb,host.length = ctypes.sizeof(proc),ctypes.sizeof(host)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(proc),proc.cb):
        raise ctypes.WinError()
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(host)):
        raise ctypes.WinError()
    return dict(rank0_working_set_bytes=proc.working,process_peak_bytes=proc.peak,
                total_system_bytes=host.total,available_system_bytes=host.available)


def configure():
    setup()
    torch.backends.fp32_precision = "ieee"
    torch.backends.mkldnn.matmul.fp32_precision = "ieee"
    torch.backends.mkldnn.conv.fp32_precision = "ieee"
    torch.backends.cudnn.benchmark = False
    controls = dict(precision=torch.backends.fp32_precision,
                    conv=torch.backends.mkldnn.conv.fp32_precision,
                    matmul=torch.backends.mkldnn.matmul.fp32_precision,
                    benchmark=torch.backends.cudnn.benchmark,
                    deterministic=torch.are_deterministic_algorithms_enabled(),
                    deterministic_warn_only=torch.is_deterministic_algorithms_warn_only_enabled(),
                    mkldnn_available=torch.backends.mkldnn.is_available(),
                    mkldnn_enabled=torch.backends.mkldnn.enabled)
    assert controls["precision"]==controls["conv"]==controls["matmul"]=="ieee"
    assert controls["deterministic"] and not controls["deterministic_warn_only"] and not controls["benchmark"]
    return controls


def sources():
    hashes = {s["path"]:digest(checked_path(s)) for s in read(LAB/"d-bindings-v1.json")["sources"]}
    for name in ("D_NUMERIC_DETAILS_V1.md","d-bindings-v1.json","d-plan-v1.json","d-profiles-v1.json",
                 "d-resources-v1.json","d_cpu_environment.py","b_models.py","b_inputs.py","b_probe.py",
                 "requirements-cpu-win-py312.txt"):
        hashes[(LAB/name).relative_to(ROOT).as_posix()] = digest(LAB/name)
    return hashes


def operator_probe(micro,accum):
    rng = torch.Generator().manual_seed(101)
    x = torch.randn(24,8,8,8,generator=rng)
    params = [torch.randn(shape,generator=rng).requires_grad_() for shape in
              ((8,8,3,3),(5,8),(24,8),(8,8))]
    assert micro*accum==24
    outputs = []
    for i in range(accum):
        start = i*micro
        h = F.conv2d(x[start:start+micro],params[0],padding=1)
        h = F.silu(F.group_norm(h,8)).repeat_interleave(2,dim=3)
        h = h.flatten(2).transpose(1,2)
        ids = torch.arange(start,start+micro)%5
        h = F.layer_norm(h+F.embedding(ids,params[1])[:,None,:],(8,),eps=1e-6)
        q,k,v = F.linear(h,params[2]).chunk(3,-1)
        w = (q @ k.transpose(1,2) / (8**.5)).softmax(dim=2)
        y = F.linear(F.gelu(w @ v,approximate="tanh"),params[3])
        assert y.dtype==torch.float32 and torch.isfinite(y).all()
        (y.square().mean((1,2)).sum()/24).backward()
        outputs.append(y.detach())
    assert all(p.grad is not None and p.grad.dtype==torch.float32 and p.grad.isfinite().all()
               and bool(p.grad.count_nonzero()) for p in params)
    norms = [float(p.grad.norm()) for p in params]
    clipped = torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True,foreach=False)
    return dict(input_sha256=tensor_sha(x),initial_parameter_hashes=[tensor_sha(p) for p in params],
                output_sha256=tensor_sha(torch.cat(outputs)),clipped_gradients=[tensor_sha(p.grad) for p in params],
                before_clip=norms,global_norm=clipped.item(),dtype="float32",microbatches=accum,slots=24)


def run(name,out,wheels):
    if not __debug__ or platform.system()!="Windows":
        raise RuntimeError("Use the Windows x64 CPU environment without -O")
    start = time.monotonic()
    target = out/("D01-"+name)
    target.mkdir(parents=True,exist_ok=False)
    result = dict(job=target.name,started_at=now(),status="running",optimizer_updates=0,weights_loaded=False)
    events = []
    def event(phase,**kwargs):
        record = dict(phase=phase,seconds=time.monotonic()-start,memory=memory(),**kwargs)
        events.append(record)
        with (target/"rank0.jsonl").open("a",encoding="utf8",newline="\n") as stream:
            stream.write(json.dumps(record,allow_nan=False)+"\n")
    try:
        event("after_import")
        control = configure()
        config, = [p for p in read(LAB/"d-profiles-v1.json")["environments"] if p["id"]==name]
        plan, = [p for p in read(LAB/"d-plan-v1.json")["jobs"] if p["id"]==target.name]
        assert plan["environment"]==name and plan["depends_on"]==["source_contract"]
        assert not config["GPU"] and config["world_size"]==1 and config["backend"] is None
        save(target/"plan.json",dict(frozen=plan,profile=config,operator_repetitions=2))
        env = environment(wheels)
        save(target/"identity.json",dict(attempt=out.name,sources=sources(),environment=env,
             profile=config,precision=control,backend_config=torch.__config__.show(),torch_cpu=torch.backends.cpu.get_cpu_capability(),
             disk_before_bytes=shutil.disk_usage(out).free,wall_limit_seconds=3600,material_used=False))
        event("after_identity")
        trials = []
        for trial in (1,2):
            sample = operator_probe(config["microbatch"],config["accumulation"])
            event("operators",trial=trial,**sample)
            trials.append(sample)
        assert trials[0]==trials[1] and time.monotonic()-start < 3600
        result.update(status="completed",repetitions=len(trials),operator_examples=48,capabilities={
            "fp32":"pass","strict_determinism_probed_ops":"pass","bf16_autocast":"not_applicable",
            "fp16_autocast_and_scaler":"not_applicable","communication_backend":"not_applicable"},
            scope="Two identical CPU probes, including backward and clipping. No training or D02 equivalence claim.")
    except Exception:
        result.update(status="failed",error=traceback.format_exc())
        raise
    finally:
        event("finish",status=result["status"])
        result["ended_at"]=now()
        save(target/"result.json",result)
        save(target/"resources.json",dict(boundary="After imports to finish. One process, no coordinator or GPU.",
            observed_process_peak=events[-1]["memory"]["process_peak_bytes"],
            simultaneous_sample_peak=max(e["memory"]["rank0_working_set_bytes"] for e in events),
            min_sampled_available_ram=min(e["memory"]["available_system_bytes"] for e in events),
            gpu_allocated=None,gpu_reserved=None,seconds=events[-1]["seconds"]))
        save(target/"manifest.json",{f.name:dict(bytes=f.stat().st_size,sha256=digest(f)) for f in sorted(target.iterdir())})
    print(result)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--environment",choices=PROFILES,required=True)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--wheels",required=True,type=Path)
    args=parser.parse_args()
    run(args.environment,args.out,args.wheels)
