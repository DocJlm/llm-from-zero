"""Read the fourth-part ZIP, test the two new exercises and verify the slider's real measurements."""
from copy import deepcopy
from hashlib import sha256
from importlib import import_module
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy
import torch
from part17_reader_zip import ROOT, HERE, digest, read, write

pack = import_module("part04-reader-pack")
replay = import_module("part04-project-replay")
WORK = ROOT/"tmp/topics-cpu-20261213"


def run(path, *args):
    return json.loads(replay.run(path,*args)[0])


def test_altered(audit,path,selected,latest,history):
    """Try damage only in the disposable extraction. The reader files stay untouched."""
    rejected = []
    def attempt(field,name,original,change):
        candidate = deepcopy(original)
        change(candidate)
        file = path/name
        old = file.read_bytes()
        try:
            if name.endswith(".pt"):
                torch.save(candidate,file)
            else:
                file.write_bytes(json.dumps(candidate).encode("utf-8"))
            try:
                audit.inspect_run(path)
            except ValueError as exc:
                assert field in str(exc),str(exc)
                rejected.append(str(exc))
            else:
                raise AssertionError(field)
        finally:
            file.write_bytes(old)
    def best(field,change):
        attempt("best.pt."+field,"best.pt",selected,change)
    def last(field,change):
        attempt("latest.pt."+field,"latest.pt",latest,change)
    def log(field,change):
        attempt("history.json."+field,"history.json",history,change)
    # Both step 11 and step 17 have three hits. This substitution evades an accuracy check.
    best("model.",lambda d:d.update(model=latest["model"]))
    best("step",lambda d:d.update(step=17))
    best("model.feature_scale",lambda d:d["model"]["feature_scale"].add_(1))
    best("model.output.bias",lambda d:d["model"]["output.bias"].add_(1e-9))
    best("model.hidden.weight: dtype",lambda d:d["model"].update({"hidden.weight":d["model"]["hidden.weight"].float()}))
    best("model.hidden.weight: shape",lambda d:d["model"].update({"hidden.weight":d["model"]["hidden.weight"].T}))
    best("validation.samples[0].prediction",lambda d:d["validation"]["samples"][0].update(prediction=-1))
    last("optimizer.state.0.momentum_buffer",lambda d:d["optimizer"]["state"][0]["momentum_buffer"].zero_())
    last("best.step",lambda d:d["best"].update(step=17))
    last("history[2].ids[0]",lambda d:d["history"][2]["ids"].reverse())
    last("contract.recipe.shuffle_seed",lambda d:d["contract"]["recipe"].update(shuffle_seed=1))
    log("history[1].ids[0]",lambda d:d["history"][1]["ids"].reverse())
    log("history[16].valid_loss",lambda d:d["history"][16].update(valid_loss=0.0))
    log("best_step",lambda d:d.update(best_step=17))
    log("contract.validation",lambda d:d["contract"].update(validation="different"))
    assert len(rejected)==len(set(rejected))==15
    assert audit.inspect_run(path)["verified"]
    return rejected


def test_storage(folder):
    sys.path.insert(0,str(folder))
    audit = import_module("check_selection")
    assert Path(audit.__file__).resolve().parent==folder
    data = ROOT/"docs/.vitepress/theme/data"
    graph = read(data/"topic-checkpoints.json")
    storage = read(data/"topic-storage.json")
    assert len(graph)==len(storage["trace"])==48 and not (folder/"topic-test.json").exists()
    runs = {}
    for key,args in (("cut",["--until","17"]),("joined",["--resume","cut/latest.pt"]),("at13",["--until","13"])):
        run(folder,"train_topics.py","--out",key,*args)
        summary = run(folder,"check_selection.py",key,"--trace")
        trace = summary.pop("trace")
        k = summary["last"]
        assert summary["verified"] and summary["parameters"]==storage["parameters"]==59
        assert trace==storage["trace"][:k] and len(trace)==k
        assert summary["selected"]==11 and summary["changed"]==(49 if k==48 else 48)
        assert summary["selected_hits"]==3 and summary["delayed_hits"]==(2 if k==13 else 3)
        assert summary["selected_loss"]==graph[10]["loss"] and summary["delayed_loss"]==graph[k-1]["loss"]
        for i,row in enumerate(trace,1):
            winner = max(graph[:i],key=lambda r:r["hits"])["step"]
            assert row["step"]==i and row["selected"]==winner
            assert (row["changed"]==0)==(winner==i)==(row["max_abs"]==0)
        runs[key] = summary
    assert not (folder/"topic-test.json").exists()
    trace = storage["trace"]
    assert len(trace)==48
    assert sum(graph[i]["hits"]==graph[q["selected"]-1]["hits"] and q["changed"]>0
               for i,q in enumerate(trace))==43
    cut = folder/"cut"
    best,last = [torch.load(cut/name,weights_only=True,map_location="cpu") for name in ("best.pt","latest.pt")]
    rejected = test_altered(audit,cut,best,last,read(cut/"history.json"))
    replay.run(folder,"check_selection.py","missing",error="检查未通过")
    return dict(runs=runs,steps=48,tie_does_not_update=True,held_out_present=False,
                new_selection_steps=[q["step"] for q in trace if q["changed"]==0],
                same_hits_different_parameters=sum(graph[i]["hits"]==graph[q["selected"]-1]["hits"] and q["changed"]>0
                                                   for i,q in enumerate(trace)),
                changed_inputs_rejected=rejected,storage_sha256=digest(data/"topic-storage.json"))


def manual(width,pad,keys,pool):
    rows = [[1,1,10],[2,2,20]]+[[pad,pad,pad]]*(width-2)
    source = rows[:2] if keys else rows
    values = []
    for q,_,_ in rows:
        logits = [q*k for _,k,_ in source]
        weights = [math.exp(score-max(logits)) for score in logits]
        values.append(sum(w*x[2] for w,x in zip(weights,source))/sum(weights))
    keep = values[:2] if pool else values
    return values,sum(keep)/len(keep)


def test_padding(folder):
    sys.path.insert(0,str(folder))
    module = import_module("padding_check")
    assert Path(module.__file__).resolve().parent==folder
    commands = [[],["--width","2"],["--width","4"],["--width","11","--pad","-20"]]
    runs = [run(folder,"padding_check.py",*cmd) for cmd in commands]
    assert runs[0]==runs[2]
    errors = []
    for a,b in (("--width","1"),("--width","33"),("--pad","nan"),("--pad","inf")):
        replay.run(folder,"padding_check.py",a,b,error="choose a width")
        errors.append([a,b])
    maximum = 0.
    for width in range(2,33):
        for fill in (-20.,-1.,0.,.5,20.):
            result = module.experiment(width,fill)
            for name,values in result["cases"].items():
                rows,average = manual(width,fill,name in ("keys","both"),name in ("pool","both"))
                expected = rows[:2]+[average]
                actual = values["first_two"]+[values["mean"]]
                if width>2:
                    expected.append(rows[2])
                    actual.append(values["first_extra"])
                maximum = max(maximum,*(abs(x-y) for x,y in zip(expected,actual,strict=True)))
                if name=="both":
                    assert values["padded_gradient_l1"]==0.
    assert maximum<1e-11
    assert math.isclose(runs[0]["cases"]["keys"]["padded_gradient_l1"],1.25)
    attention = module.make_attention()
    x = torch.tensor([[[1.,1.,10.],[2.,2.,20.],[0.,0.,0.],[0.,0.,0.]]],dtype=torch.float64)
    lengths = torch.tensor([2])
    for wrong in [torch.tensor([0]),torch.tensor([5]),torch.tensor([-1]),torch.tensor([1,2]),torch.tensor([1.5])]:
        try:
            module.forward(attention,x,wrong,True,True)
        except ValueError:
            continue
        raise AssertionError(wrong)
    gradients = {}
    for key,pool in [(False,False),(False,True),(True,False),(True,True)]:
        delta = 1e-5
        def value(t):
            return module.forward(attention,t,lengths,key,pool)[1].item()
        inp = x.clone().requires_grad_()
        derivative, = torch.autograd.grad(module.forward(attention,inp,lengths,key,pool)[1].sum(),inp)
        gaps = []
        for i in range(x.numel()):
            h = torch.zeros_like(x)
            h.flatten()[i] = delta
            approx = (value(x+h)-value(x-h))/(2*delta)
            gaps.append(abs(approx-derivative.flatten()[i].item()))
        assert max(gaps)<1e-8
        gradients[f"keys={key},pool={pool}"] = max(gaps)
    return dict(commands=commands,outputs=runs,cli_refused=errors,bad_lengths_rejected=5,
                width_range=[2,32],fills=[-20,-1,0,.5,20],cases=31*5*4,largest_scalar_difference=maximum,
                finite_difference_coordinates=48,step=delta,max_gradient_error=gradients)


def main():
    torch.set_num_threads(1)
    files = pack.pack(False)
    history = read(HERE/"part04-project-replay.json")
    older = history["members"]
    change = {k for k,v in files.items() if k not in older or checksum(v)!=older[k]}
    assert not older.keys()-files.keys()
    assert change=={"README.md","labs/16-validation-checkpoints/README.md","labs/17-training-diagnostics/topic-project.md",
                    "labs/17-training-diagnostics/check_selection.py","labs/16-validation-checkpoints/padding_check.py"}
    prior = read(WORK/"five-fixed.json")
    assert prior["archive_sha256"]==digest(pack.ZIP)
    assert prior["checks"]==history["checks"] and prior["history"]==history["history"]
    assert prior["equal_model_optimizer_best_and_history"] and prior["held_out_absent_during_training"]
    assert prior["evaluation"]["test"]==history["evaluation"]["test"]
    wheel, = read(WORK/"numpy.json")["install"]
    assert wheel["metadata"]["version"]==numpy.__version__
    with TemporaryDirectory(dir=ROOT/"tmp") as temp, ZipFile(pack.ZIP) as z:
        folder = Path(temp).resolve()/"复查 第四编"
        for name in files:
            if name.endswith("/topic-test.json"):
                continue
            item = folder/name
            item.parent.mkdir(parents=True,exist_ok=True)
            item.write_bytes(z.read(name))
        result = dict(driver=digest(Path(__file__)),archive=digest(pack.ZIP),previous_archive=history["archive_sha256"],
                      changed_members=sorted(change),members=len(files),torch=str(torch.__version__),
                      numpy=numpy.__version__,python=sys.version.split()[0],
                      numpy_wheel_sha256=wheel["download_info"]["archive_info"]["hashes"]["sha256"],
                      prior_verifier=digest(Path(replay.__file__)),pack=digest(Path(pack.__file__)),
                      five_lab_checks=prior["checks"],full_history_matches_previous=True,
                      held_out_correct=prior["evaluation"]["test"]["correct"],
                      storage=test_storage(folder/"labs/17-training-diagnostics"),
                      padding=test_padding(folder/"labs/16-validation-checkpoints"))
    output = HERE/"topic-storage-cpu.json"
    if output.exists() and "--record" not in sys.argv[1:]:
        assert result==read(output)
    else:
        write(output,result)
    print(result["storage"]["same_hits_different_parameters"],result["padding"]["largest_scalar_difference"])


def checksum(b):
    return sha256(b).hexdigest()


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    main()
