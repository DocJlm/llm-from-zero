"""Lab110 D03 CPU diagnostics. Three sequential processes: 20, 7, then 13 successful steps."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import traceback
from datetime import datetime,timezone

LAB=Path(__file__).resolve().parent
PHASES={"continuous":(0,20),"prefix":(0,7),"suffix":(7,20)}


def read(path):
    return json.loads(path.read_bytes())


def save(path,record):
    path.write_bytes((json.dumps(record,indent=2,allow_nan=False)+"\n").encode())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def rows(folder):
    return [json.loads(s) for s in (folder/"rank0.jsonl").read_bytes().splitlines()]


def host_sample(parent):
    from d_cpu_environment import memory
    result=memory()
    api=ctypes.windll.kernel32
    api.OpenProcess.restype=ctypes.c_void_p
    class Usage(ctypes.Structure):
        _fields_=[("size",ctypes.c_uint32),("faults",ctypes.c_uint32),
                  ("peak",ctypes.c_size_t),("rss",ctypes.c_size_t),("other",ctypes.c_size_t*6)]
    def rss(pid):
        handle=ctypes.c_void_p(api.OpenProcess(0x0410,False,pid))
        if not handle:
            raise ctypes.WinError()
        try:
            data=Usage()
            data.size=ctypes.sizeof(data)
            if not ctypes.windll.psapi.GetProcessMemoryInfo(handle,ctypes.byref(data),data.size):
                raise ctypes.WinError()
            return data.rss
        finally:
            api.CloseHandle(handle)
    result["coordinator_working_set_bytes"]=rss(parent)
    result["launcher_working_set_bytes"]=rss(os.getppid()) if parent!=os.getppid() else 0
    result["sampled_sum_bytes"]=sum(v for k,v in result.items() if k.endswith("_working_set_bytes"))
    return result


JOBS={r["id"]:r for r in read(LAB/"d-plan-v1.json")["jobs"] if r["group"]=="D03"
      and r["environment"] in ("B-cpu-full","B-cpu-accum")}


def dependency(opts,job):
    from d_cpu_compare import configure, verify_environment, identities, MATERIAL, CONFIGS
    model=job["model"]
    env,gate=verify_environment(opts.environment,job["environment"],opts.wheels,configure())
    parts=job["depends_on"]
    assert len(parts)==1
    prior=opts.d02/parts[0]
    receipt=read(prior/"manifest.json")
    for filename,r in receipt.items():
        path=prior/filename
        assert path.is_file() and r["bytes"]==path.stat().st_size and sha(path)==r["sha256"]
    verdict=read(prior/"result.json")
    assert verdict["job"]==prior.name and verdict["status"]=="completed" and verdict["gradient_pass"]
    d02=read(prior/"identity.json")
    assert env==d02["environment"] and gate==d02["dependency_sha256"]
    assert d02["source_sha256"]==sha(LAB/"d_cpu_compare.py") and d02["b_inputs"]==identities()
    assert all(sha(MATERIAL/k)==v for k,v in d02["train_hashes"].items())
    config,=[p for p in CONFIGS["training_configs"] if p["id"]==job["config"]]
    assert config["model"]==model and config["precision"]=="fp32" and config["global_batch"]==24
    assert read(prior/"plan.json")["config"]==config
    verify=read(opts.audit)["jobs"][prior.name]
    assert verify["passed"] and verify["manifest_sha256"]==sha(prior/"manifest.json")
    identity=dict(job=job,config=config,environment=env,training_inputs=d02["train_hashes"],
                  schedule_and_material_inputs=d02["b_inputs"],cache=None,reference="fixed D-diagnostic arrays",
                  seed=101,d01_sha256=gate,d02_sha256=verify["manifest_sha256"],audit_sha256=sha(opts.audit),
                  sources={n:sha(LAB/n) for n in ("d_cpu_compare.py","d_checkpoint.py","d_cpu_resume.py")})
    return identity,prior


def worker(opts,folder):
    start=time.monotonic()
    phase=opts.phase
    job=JOBS[opts.job]
    a,b=PHASES[phase]
    sub=folder/phase
    sub.mkdir()
    # CPython's Windows virtual environment can insert a launcher between these two processes.
    spawned=int(sys.stdin.buffer.readline())
    direct=spawned==os.getpid() and opts.parent==os.getppid()
    if not direct and spawned!=os.getppid():
        raise RuntimeError("Coordinator identity mismatch")
    identity,prior=dependency(opts,job)
    from d_checkpoint import Training, publish, committed, fault_checks, fingerprint, random_state
    import numpy as np
    import torch
    import random
    if phase=="continuous":
        save(folder/"identity.json",identity)
    else:
        assert identity==read(folder/"identity.json")
    binding=sha(folder/"identity.json")
    profile=identity["environment"]["profile"]
    micro=profile["microbatch"]
    assert micro*profile["accumulation"]==24
    process=dict(phase=phase,started_at=now(),pid=os.getpid(),parent=opts.parent,start=a,target=b,
                 direct_parent=os.getppid(),spawned_pid=spawned,
                 initialization_seconds=time.monotonic()-start,identity_sha256=binding)
    save(sub/"process.json",process)
    samples=[]
    def observe(stage):
        samples.append(dict(stage=stage,seconds=time.monotonic()-start,**host_sample(opts.parent)))
    observe("verified_inputs")
    run=Training(job["model"],micro,binding)
    assert run.initial==read(prior/"initial.json")
    process["initial_sha256"]=fingerprint(run.initial)
    observe("initial_model")
    if phase=="suffix":
        source=folder/"prefix/checkpoint"
        faults=fault_checks(source,binding,7)
        assert set(job["commit_fault_checks"])<=faults.keys()
        save(sub/"faults.json",faults)
        state=committed(source,binding,7)
        # Deliberately disturb every RNG before restoration so the test cannot rely on common startup seeds.
        random.seed(919)
        np.random.seed(919)
        torch.manual_seed(919)
        for gen in run.local.values():
            gen.manual_seed(919)
        assert fingerprint(random_state(run.local))!=fingerprint(state["rng"])
        run.restore(state)
        process["resume_sha256"]=fingerprint(run.snapshot())
        process["source_commit_sha256"]=sha(source/"COMMITTED.json")
        observe("restored")
    assert run.completed==a and run.attempts==a
    with (sub/"rank0.jsonl").open("x",encoding="utf8",newline="\n") as f:
        for step in range(a+1,b+1):
            if shutil.disk_usage(folder).free<2*2**30:
                raise OSError("Insufficient disk reserve")
            t=time.monotonic()
            event=run.advance()
            if step<=4:
                assert event["batch"]==read(prior/f"batch-{step}.json")
            f.write(json.dumps(event,allow_nan=False)+"\n")
            f.flush()
            observe(f"step-{step}")
            samples[-1]["step_seconds"]=time.monotonic()-t
            if time.monotonic()>=opts.deadline:
                publish(sub/"interrupted",run.snapshot())
                raise TimeoutError("Time limit at a complete update")
    end=run.snapshot()
    observe("before_save")
    publish(sub/"checkpoint",end)
    check=committed(sub/"checkpoint",binding,b)
    assert fingerprint(end)==fingerprint(check)
    process["final_state_sha256"]=fingerprint(check)
    if phase=="suffix":
        reference=committed(folder/"continuous/checkpoint",binding,20)
        assert reference.keys()==check.keys()
        matched={key:fingerprint(reference[key])==fingerprint(check[key]) for key in reference}
        save(sub/"state_comparison.json",matched)
        assert all(matched.values())
    observe("after_save_and_check")
    save(sub/"resources.json",dict(samples=samples,seconds=time.monotonic()-start,
         peak_rank0=max(r["process_peak_bytes"] for r in samples),
         sampled_combined_peak=max(r["sampled_sum_bytes"] for r in samples),
         min_available_ram=min(r["available_system_bytes"] for r in samples),
         gpu_allocated=None,gpu_reserved=None))
    process.update(ended_at=now(),actual_steps=run.completed-a)
    save(sub/"process.json",process)


def check_attempt(folder):
    p={s:read(folder/s/"process.json") for s in PHASES}
    assert p["prefix"]["pid"]!=p["suffix"]["pid"] and p["prefix"]["ended_at"]<=p["suffix"]["started_at"]
    assert len({item["initial_sha256"] for item in p.values()})==1
    assert p["prefix"]["final_state_sha256"]==p["suffix"]["resume_sha256"]
    assert p["continuous"]["final_state_sha256"]==p["suffix"]["final_state_sha256"]
    traces={s:rows(folder/s) for s in PHASES}
    for phase,(a,b) in PHASES.items():
        assert [r["step"] for r in traces[phase]]==list(range(a+1,b+1))
    original=traces["continuous"]
    resumed=traces["prefix"]+traces["suffix"]
    assert original==resumed
    assert original[11]["epoch"]==1 and original[11]["cursor"]==0
    assert original[0]["batch"]["ids"]==original[12]["batch"]["ids"]
    assert all(read(folder/"suffix/state_comparison.json").values())
    return dict(matched_steps=20,prefix_steps=7,suffix_steps=13,actual_updates=40,presentations=960,
                same_state=True,final_sha256=p["suffix"]["final_state_sha256"],
                faults=read(folder/"suffix/faults.json"),stream_restart_changes_target=
                original[7]["batch"]["target_sha256"]!=original[0]["batch"]["target_sha256"]
                if original[0]["ema_updated"] else None)


def coordinate(opts,folder):
    start=time.monotonic()
    folder.mkdir(parents=True,exist_ok=False)
    job=JOBS[opts.job]
    result=dict(job=job["id"],attempt=opts.out.name,started_at=now(),status="running")
    boundary={}
    try:
        model,=[m for m in read(LAB/"d-resources-v1.json")["B_states"] if m["model"]==job["model"]]
        payload=3*model["checkpoint_tensor_payload_lower_bytes"]+64*2**20
        reserve=(5*payload+3)//4+2*2**30
        free=shutil.disk_usage(folder).free
        save(folder/"plan.json",dict(job=job,payload_estimate=payload,reserve_bytes=reserve,free_before=free,
             deadline_seconds=3600,phases=PHASES,expected_presentations=960))
        if free<reserve:
            raise OSError("Insufficient space")
        for phase in PHASES:
            before=time.monotonic()
            cmd=[sys.executable,"-B","-X","utf8",str(Path(__file__).resolve()),*sys.argv[1:],
                 "--phase",phase,"--parent",str(os.getpid()),"--deadline",str(start+3600)]
            with subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.PIPE) as child:
                _,err=child.communicate(input=f"{child.pid}\n".encode("ascii"))
                if err:
                    (folder/(phase+"-stderr.txt")).write_bytes(err)
                if child.returncode:
                    raise RuntimeError(f"{phase} failed: {err.decode('utf8','replace')}")
            boundary[phase]=time.monotonic()-before
        result.update(check_attempt(folder))
        result["status"]="completed"
    except Exception:
        result.update(status="interrupted" if list(folder.glob("*/interrupted/COMMITTED.json")) else "failed",
                      error=traceback.format_exc())
        raise
    finally:
        result["ended_at"]=now()
        result["logged_updates"]={p:len(rows(folder/p)) for p in PHASES if (folder/p/"rank0.jsonl").is_file()}
        save(folder/"result.json",result)
        save(folder/"resources.json",dict(seconds=time.monotonic()-start,child_wall_seconds=boundary,
             scope="Sequential phases. Sample rank, coordinator and child launcher together. Shared pages may be counted twice.",
             bytes_before_resource_summary=sum(p.stat().st_size for p in folder.rglob("*") if p.is_file()),
             gpu_allocated=None,gpu_reserved=None))
        save(folder/"manifest.json",{p.relative_to(folder).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p))
             for p in sorted(folder.rglob("*")) if p.is_file()})
    print(job["id"],result["status"],result["logged_updates"],flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ("environment","d02","audit","out","wheels"):
        parser.add_argument("--"+n,required=True,type=Path)
    parser.add_argument("--job",required=True,choices=JOBS)
    parser.add_argument("--phase",choices=PHASES,help=argparse.SUPPRESS)
    parser.add_argument("--parent",type=int,help=argparse.SUPPRESS)
    parser.add_argument("--deadline",type=float,help=argparse.SUPPRESS)
    opts=parser.parse_args()
    if not __debug__:
        raise RuntimeError("Run without -O")
    (worker if opts.phase else coordinate)(opts,opts.out/opts.job)
