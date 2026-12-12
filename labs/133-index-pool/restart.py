"""Two-process (sequential) restart exercise for the small Lab133 CPU gate. Local files only."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
TRAIN = HERE / "train.py"
ORIGINAL = "cf789469276c2600fb688941cb3eda74f9dda27954992504f42fd6bea8b277d9"
CUT = 512
LAST = 1024
SEEDS = [133, 134, 135]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def writer(path, obj):
    with path.open("xb") as f:
        f.write((json.dumps(obj, indent=2, allow_nan=False) + "\n").encode())


def lesson():
    require(digest(TRAIN) == ORIGINAL, "Use this exercise's original Lab133 train.py")
    spec = spec_from_file_location("indexpool_lesson", TRAIN)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def equal(a, b, where="state"):
    if isinstance(a, torch.Tensor):
        require(isinstance(b, torch.Tensor) and a.dtype == b.dtype and torch.equal(a,b), where)
    elif isinstance(a, dict):
        require(isinstance(b, dict) and a.keys() == b.keys(), where)
        for k in a:
            equal(a[k], b[k], f"{where}.{k}")
    elif isinstance(a, (tuple,list)):
        require(type(a) is type(b) and len(a) == len(b), where)
        for i,x in enumerate(a):
            equal(x,b[i],f"{where}[{i}]")
    else:
        require(type(a) is type(b) and a == b, where)


def key(lab, data, seed):
    return dict(seed=seed, train_sha256=ORIGINAL, driver=digest(Path(__file__)), cut=CUT,
                last=LAST, torch=str(torch.__version__), tensors={k:lab.tensor_sha(v) for k,v in data.items()})


def best_of(history):
    return min(history, key=lambda row: (row["mean_KL"],row["step"]))


def state_at(folder, number, identity):
    record = read(folder/"record.json")
    require(record["identity"] == identity and record["step"] == number, "Unexpected data, seed, step or code")
    require(digest(folder/"state.pt") == record["checkpoint_sha256"], "Checkpoint digest mismatch")
    require(digest(folder/"updates.jsonl") == record["log_sha256"], "Training log digest mismatch")
    state = torch.load(folder/"state.pt", map_location="cpu", weights_only=True)
    require(state["identity"] == identity and state["step"] == number, "Checkpoint identity mismatch")
    require([r["step"] for r in state["validation"]] == list(range(256,number+1,256)), "Validation history missing")
    require(state["best"] == best_of(state["validation"]) == record["best"], "Unexpected selected step")
    return state


def restore(lab, state, seed):
    model = lab.Gate()
    opt = lab.make_optimizer(model)
    sample = torch.Generator().manual_seed(seed)
    if state is not None:
        model.load_state_dict(state["model"])
        opt.load_state_dict(deepcopy(state["optimizer"]))
        sample.set_state(state["sampling_rng"])
        torch.set_rng_state(state["torch_rng"])
    return model, opt, sample


def compute(lab, data, seed, out, previous=None):
    require(not out.exists(), "Choose a new output directory")
    identity = key(lab,data,seed)
    state = None if previous is None else state_at(previous, CUT, identity)
    first, stop = (1,CUT) if state is None else (CUT+1,LAST)
    history = [] if state is None else state["validation"].copy()
    winner = None if state is None else state["best_model"]
    model,opt,sample = restore(lab,state,seed)
    out.mkdir(parents=True, exist_ok=False)
    start_global = torch.get_rng_state().clone()
    with (out/"updates.jsonl").open("x",encoding="utf8",newline="\n") as log:
        for number in range(first,stop+1):
            row = lab.step(model,opt,data,sample,number)
            log.write(json.dumps(row,allow_nan=False)+"\n")
            if number % 256 == 0:
                current = lab.evaluate(model,data,data["validation_ids"])
                report = {"step":number, **{k:current[k] for k in ("mean_KL","mean_top8_recall","mean_teacher_mass")}}
                if not history or report["mean_KL"] < best_of(history)["mean_KL"]:
                    winner = deepcopy(model.state_dict())
                history.append(report)
    best = best_of(history)
    require(torch.equal(start_global,torch.get_rng_state()), "This lesson expects a dedicated batch generator")
    state = dict(step=stop, identity=identity, model=model.state_dict(), optimizer=opt.state_dict(),
                 sampling_rng=sample.get_state(), torch_rng=torch.get_rng_state(),
                 validation=history, best=best, best_model=winner)
    torch.save(state,out/"state.pt")
    summary = dict(step=stop, identity=identity, first_step=first, updates=stop-first+1, validation=history,
                   best=best, checkpoint_sha256=digest(out/"state.pt"), log_sha256=digest(out/"updates.jsonl"))
    if previous is not None:
        summary["best_if_only_new_candidates_count"] = best_of([r for r in history if r["step"]>CUT])
    writer(out/"record.json",summary)
    print("updates",first,stop,"selected",best["step"])
    if previous is not None:
        print("if only new candidates counted",summary["best_if_only_new_candidates_count"]["step"])


def lines(path):
    return [json.loads(s) for s in path.read_bytes().splitlines()]


def check(lab,data,seed,first,last,reference):
    identity = key(lab,data,seed)
    part, full = state_at(first,CUT,identity),state_at(last,LAST,identity)
    manifest = read(reference/"dataset-manifest.json")
    require({k:r["raw_tensor_sha256"] for k,r in manifest["tensors"].items()} == identity["tensors"],
            "Data or split mismatch")
    ref = reference/f"seed-{seed}"
    rows = lines(first/"updates.jsonl") + lines(last/"updates.jsonl")
    require([r["step"] for r in rows] == list(range(1,LAST+1)), "Skipped or repeated update")
    equal(rows,lines(ref/"training.jsonl"),"continuous log")
    report = read(ref/"report.json")
    equal(full["validation"],report["validation"],"validation")
    require(full["best"]["step"] == report["selected_step"], "Selection mismatch")
    selected = torch.load(ref/"best-validation.pt",map_location="cpu",weights_only=True)
    equal(full["best_model"],selected["model"],"selected model")
    global_matches = []
    for number,state,filename in [(CUT,part,"resume-step512.pt"), (LAST,full,"final-step1024.pt")]:
        saved = torch.load(ref/filename,map_location="cpu",weights_only=True)
        require(saved["step"] == number, "Wrong reference step")
        for name in ("model","optimizer","sampling_rng"):
            equal(state[name],saved[name],name)
        global_matches.append(torch.equal(state["torch_rng"],saved["torch_rng"]))
    print(json.dumps(dict(seed=seed, compared_steps=len(rows), best_step=full["best"]["step"],
                          post_restart_only=best_of(full["validation"][2:])["step"],
                          global_matches_reference=global_matches, checked_model_optimizer_batch_rng=True)))


def main():
    p = ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action",required=True)
    for action in ("start","finish","check"):
        parser = sub.add_parser(action)
        parser.add_argument("--seed",type=int,choices=SEEDS,default=133)
        if action != "start":
            parser.add_argument("--first",type=Path,required=True)
        if action == "check":
            parser.add_argument("--last",type=Path,required=True)
            parser.add_argument("--reference",type=Path,required=True)
        else:
            parser.add_argument("--out",type=Path,required=True)
    args = p.parse_args()
    if not __debug__:
        p.error("Enable assertions for train.py")
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(args.seed)
    lab = lesson()
    data = lab.generate()
    if args.action == "check":
        check(lab,data,args.seed,args.first,args.last,args.reference)
    else:
        compute(lab,data,args.seed,args.out,getattr(args,"first",None))


if __name__ == "__main__":
    main()
