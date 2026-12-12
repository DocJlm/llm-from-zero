"""Check the two-phase Lab133 exercise against shipped and newly trained continuous runs."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

import torch
import reader_125_135 as archive
from part17_reader_zip import ROOT,HERE,read,write,digest

BASE = ROOT/"labs/133-index-pool"


def run_phases(work):
    # Deliberately exit one Python process at the cut and start a fresh one.
    test = work/"restart"
    test.mkdir()
    for filename in ("restart.py","train.py"):
        shutil.copyfile(BASE/filename, test/filename)
    for seed in (133,134,135):
        a,b = f"first-{seed}",f"last-{seed}"
        steps = []
        for command in [f"start --out {a}",f"finish --first {a} --out {b}",
                        f"check --first {a} --last {b} --reference ../133-0/lab133/training-run-v1",
                        f"check --first {a} --last {b} --reference ../133-0/lab133/my-training-run"]:
            cmd=f"python -B -X utf8 restart.py {command} --seed {seed}"
            result=archive.run(test,cmd)
            steps.append(dict(cmd=cmd,result=result.stdout.decode().strip()))
        write(test/f"steps-{seed}.json",steps)


def read_pt(path):
    return torch.load(path,map_location="cpu",weights_only=True)


def compare_files(api, old, new):
    for key in ("gradient-check.json","dataset-manifest.json","dataset.pt"):
        assert digest(old/key) == digest(new/key),key
    a,b = read(old/"summary.json"),read(new/"summary.json")
    assert set(a) == set(b) and [k for k in a if a[k]!=b[k]] == ["elapsed_seconds"]
    assert a["three_run_training_updates"] == 3072
    results = {}
    for seed in api.SEEDS:
        label=f"seed-{seed}"
        for file in ("training.jsonl","report.json","best-validation.pt"):
            assert digest(old/label/file) == digest(new/label/file),file
        for file in ("resume-step512.pt","final-step1024.pt"):
            x,y = old/label/file, new/label/file
            left,right = read_pt(x),read_pt(y)
            same_global=torch.equal(left.pop("torch_rng"),right.pop("torch_rng"))
            api.equal(left,right)
            results[label+"/"+file]=dict(shipped=digest(x),trained=digest(y),global_equal=same_global)
    return dict(refit_summary=digest(new/"summary.json"),saved_summary=digest(old/"summary.json"),
                identical_logs_reports_winners=9,comparisons=results)


def repeat_tail(api, lab, data, ref, seed):
    directory = ref/f"seed-{seed}"
    checkpoint = read_pt(directory/"resume-step512.pt")
    assert checkpoint["step"] == 512 and checkpoint["seed"]==seed and "best_model" not in checkpoint
    target = read_pt(directory/"final-step1024.pt")
    rows = api.lines(directory/"training.jsonl")
    model,opt,rng = api.restore(lab,checkpoint,seed)
    first_state = None
    updates = 0
    for n in range(513,1025):
        row=lab.step(model,opt,data,rng,n)
        assert row == rows[n-1]
        if n==513:
            first_state = deepcopy(model.state_dict())
        updates += 1
    api.equal(model.state_dict(),target["model"])
    api.equal(opt.state_dict(),target["optimizer"])
    assert torch.equal(rng.get_state(),target["sampling_rng"])
    assert torch.equal(checkpoint["torch_rng"],torch.get_rng_state()) and torch.equal(torch.get_rng_state(),target["torch_rng"])

    probes = {}
    for omit in ("optimizer","sampler","step","global"):
        model,opt,rng = api.restore(lab,checkpoint,seed)
        if omit=="optimizer":
            opt = lab.make_optimizer(model)
        if omit=="sampler":
            rng.manual_seed(seed)
        if omit=="global":
            torch.manual_seed(1)
            assert not torch.equal(torch.get_rng_state(),checkpoint["torch_rng"])
        altered=lab.step(model,opt,data,rng,1 if omit=="step" else 513)
        delta=max(float((first_state[k]-x).abs().max()) for k,x in model.state_dict().items())
        probes[omit]=dict(max_parameter_difference=delta,training_row_equal=altered==rows[512],
                          same_batch=altered["batch_index_sha256"]==rows[512]["batch_index_sha256"],lr=altered["lr"])
        assert (delta==0)==(omit=="global")
        assert (altered==rows[512])==(omit in ("global","optimizer"))
        assert probes[omit]["same_batch"] == (omit!="sampler")
    return dict(seed=seed,old_checkpoint_steps=updates,final_model_optimizer_and_both_rng_equal=True,one_step_controls=probes)


def reject_changes(api, first, identity):
    failures={}
    for name,message in [("seed","Unexpected data"),("pt","Checkpoint digest"),("log","Training log"),
                         ("missing","Validation history"),("winner","Unexpected selected")]:
        with TemporaryDirectory(dir=first.parent) as tmp:
            path=Path(tmp)/"cut"
            shutil.copytree(first,path)
            expected=identity.copy()
            if name=="seed":
                expected["seed"]+=1
            elif name in ("log","pt"):
                with (path/("state.pt" if name=="pt" else "updates.jsonl")).open("ab") as out:
                    out.write(b"x")
            else:
                state=read_pt(path/"state.pt")
                if name=="missing":
                    state["validation"].pop(0)
                else:
                    state["best"]=state["validation"][-1]
                torch.save(state,path/"state.pt")
                meta=read(path/"record.json")
                meta["checkpoint_sha256"]=digest(path/"state.pt")
                write(path/"record.json",meta)
            try:
                api.state_at(path,512,expected)
            except ValueError as e:
                assert message in str(e)
                failures[name]=str(e)
            else:
                raise AssertionError(name)
    return failures


def verify(work):
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    test=work/"restart"
    folder=archive.exercise(work,133)
    base=folder/"training-run-v1"
    assert digest(BASE/"train.py")==digest(test/"train.py")==digest(folder/"train.py")
    assert digest(BASE/"restart.py")==digest(test/"restart.py")
    spec=importlib.util.spec_from_file_location("gate_restart",test/"restart.py")
    api=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(api)
    lab=api.lesson()
    data=lab.generate()
    api.equal(data,read_pt(base/"dataset.pt"))
    checks=compare_files(api,base,folder/"my-training-run")
    results=[]
    for seed in api.SEEDS:
        first,last=test/f"first-{seed}",test/f"last-{seed}"
        commands=read(test/f"steps-{seed}.json")
        assert len(commands)==4 and all(json.loads(r["result"])["compared_steps"]==1024 for r in commands[2:])
        for reference in (base,folder/"my-training-run"):
            api.check(lab,data,seed,first,last,reference)
        summary=read(last/"record.json")
        assert summary["best"]["step"] == 256 and summary["best_if_only_new_candidates_count"]["step"]==768
        score=repeat_tail(api,lab,data,base,seed)
        results.append(dict(**score,phases=commands,validation=summary["validation"],
                            history_kept=256,history_forgotten=768,first=digest(first/"record.json"),
                            last=digest(last/"record.json")))
    rejected=reject_changes(api,test/"first-133",api.key(lab,data,133))
    before=digest(test/"first-133/state.pt")
    blocked=archive.run(test,"python -B -X utf8 restart.py start --out first-133",fail=True)
    assert b"Choose a new output directory" in blocked.stderr and digest(test/"first-133/state.pt")==before
    result=dict(driver=digest(Path(__file__)),trainer=digest(BASE/"train.py"),program=digest(BASE/"restart.py"),
                torch=torch.__version__,cpu_threads=torch.get_num_threads(),refit=checks,controls=rejected,
                overwrite_refused=True,runs=results)
    write(HERE/"gate-restart-cpu.json",result)
    print("Legacy continuation",sum(r["old_checkpoint_steps"] for r in results),"steps",rejected)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions")
    directory=Path(sys.argv[2]).resolve(strict=True)
    {"exercise":run_phases,"verify":verify}[sys.argv[1]](directory)
