"""Replay one D03 trajectory and isolate three mistakes. Never overwrite the saved checkpoints."""
import argparse
from pathlib import Path

from d_cpu_environment import configure
from d_checkpoint import (Training, committed, fault_checks, fingerprint, generator,
                          backward, update)
from b_inputs import LAB, ROOT, MATERIAL, read, digest
from b_probe import save
from d_cpu_resume import check_attempt, rows

import torch


BASE = ROOT/"research/first-edition-review/part16-lab110/d03-v2/D03-D64-L4-P2--B-cpu-accum--fp32"
BRANCHES = ("restore","fresh_adam","fresh_noise","reset_ema")


def verify_inputs():
    for relative,entry in read(BASE/"manifest.json").items():
        path = BASE/relative
        if not path.resolve().is_relative_to(BASE.resolve()) or digest(path)!=entry["sha256"]:
            raise ValueError(f"Changed evidence: {relative}")
    info = read(BASE/"identity.json")
    for name,checksum in info["sources"].items():
        if digest(LAB/name)!=checksum:
            raise ValueError(f"Different resume implementation: {name}")
    for name,checksum in info["training_inputs"].items():
        if digest(MATERIAL/name)!=checksum:
            raise ValueError(f"Different data: {name}")
    for relative,checksum in info["environment"]["sources"].items():
        path = ROOT/relative
        if path.suffix==".py" and path.name in ("b_inputs.py","b_models.py","b_probe.py","d_cpu_environment.py"):
            assert digest(path)==checksum
    assert digest(LAB/"b-layout-v1.json")==info["schedule_and_material_inputs"]["labs/110-diffusion-transformer/b-layout-v1.json"]
    assert check_attempt(BASE)["matched_steps"]==20
    return digest(BASE/"identity.json")


def replay(mode,identity):
    run = Training("D64-L4-P2",2,identity)
    saved = committed(BASE/"prefix/checkpoint",identity,7)
    run.restore(saved)
    if mode=="fresh_adam":
        # Retain the very same parameters and hyperparameters, discard only Adam's buffers and step.
        run.opt.state.clear()
    elif mode=="fresh_noise":
        run.local["noise_LAT"] = generator("stream",101,"D-diagnostic-noise_LAT")
    elif mode=="reset_ema":
        with torch.no_grad():
            for k,v in run.net.state_dict().items():
                run.ema[k].copy_(v)
    records=[]
    for step in range(8,21):
        if mode=="fresh_adam":
            batch,args,target=run.batch()
            gradients,stats=backward(run.net,args,target,24,run.micro)
            _,norm=update(run.net,run.opt,run.ema,step-7)
            run.completed=run.attempts=step
            run.epoch,run.cursor=step//12,(step%12)*24
            info=dict(step=step,batch=batch,loss_hex=stats["loss"].hex(),preclip_hex=norm.hex(),
                      gradient_sha256=fingerprint(gradients),model_sha256=fingerprint(run.net.state_dict()),
                      adam_sha256=fingerprint(run.opt.state_dict()),ema_sha256=fingerprint(run.ema))
        else:
            info=run.advance()
        records.append(dict(step=step,loss=float.fromhex(info["loss_hex"]),loss_hex=info["loss_hex"],
                            batch_ids=info["batch"]["ids"],target=info["batch"]["target_sha256"],
                            time=info["batch"]["argument_hashes"][1],conditions=info["batch"]["argument_hashes"][2],
                            gradient=info["gradient_sha256"],weights=info["model_sha256"],
                            adam=info["adam_sha256"],ema=info["ema_sha256"]))
    return records


def main(out):
    if out.exists() or not __debug__:
        raise ValueError("Run without -O and use a new output file")
    configure()
    identity=verify_inputs()
    rejected=fault_checks(BASE/"prefix/checkpoint",identity,7)
    reference=rows(BASE/"continuous")
    trials={mode:replay(mode,identity) for mode in BRANCHES}
    actual=trials["restore"]
    fields=("batch_ids","target","time","conditions","loss_hex","gradient","weights","adam","ema")
    divergence={}
    for name,candidate in trials.items():
        divergence[name]={key:next((b["step"] for a,b in zip(actual,candidate,strict=True)
                                     if a[key]!=b[key]),None) for key in fields}
    for rec,expected in zip(actual,reference[7:],strict=True):
        assert rec["batch_ids"]==expected["batch"]["ids"] and rec["target"]==expected["batch"]["target_sha256"]
    assert trials["fresh_noise"][0]["target"]==reference[0]["batch"]["target_sha256"]
    for mode in BRANCHES:
        assert all(divergence[mode][key] is None for key in ("batch_ids","time","conditions"))
    assert divergence["fresh_adam"]["loss_hex"]==9 and divergence["fresh_adam"]["weights"]==8
    assert divergence["fresh_adam"]["gradient"]==9 and divergence["fresh_noise"]["loss_hex"]==8
    assert divergence["reset_ema"]["ema"]==8
    assert all(value is None for key,value in divergence["reset_ema"].items() if key!="ema")
    matches = [r["step"] for r,s in zip(actual,reference[7:],strict=True)
               if r["loss_hex"]==s["loss_hex"] and r["weights"]==s["model_sha256"] and r["ema"]==s["ema_sha256"]
               and r["gradient"]==s["gradient_sha256"] and r["adam"]==s["adam_sha256"]]
    result = dict(job=BASE.name,source_commit=digest(BASE/"prefix/checkpoint/COMMITTED.json"),
                  compare="First changed post-update state or pre-update loss relative to the correct replay. "
                          "Null means unchanged over steps 8 through 20.",
                  exact_replay_steps=matches,rejected=rejected,divergence=divergence,records=trials,
                  diagnostic_only_updates=52,registered_updates=0)
    save(out,result)
    print("Matched archived steps:",matches)
    for mode in BRANCHES:
        print(mode,"losses 8 and 9:",[r["loss"] for r in trials[mode][:2]],"first changes:",divergence[mode])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    main(parser.parse_args().out)
