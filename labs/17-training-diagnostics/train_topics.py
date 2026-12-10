"""Train the nine-request classifier, select on validation, and resume a saved update."""
import argparse
import copy
from hashlib import sha256
import json
from pathlib import Path
import platform
from tempfile import TemporaryDirectory

import torch
from torch.nn import functional as F

from topic_project import HERE, fingerprint, load_rows, predictions, representation, tensors
from training_diagnostics import CLASS_NAMES, CONFIG, RECORDS, configure, make_model

RECIPE = dict(steps=48, batch=3, lr=.12, momentum=.8, init_seed=CONFIG["seed"],
              shuffle_seed=73, selection="most validation hits, earliest tied step")


def batch_indices(step, n):
    per_epoch = (n + RECIPE["batch"] - 1) // RECIPE["batch"]
    epoch, slot = divmod(step - 1, per_epoch)
    generator = torch.Generator().manual_seed(RECIPE["shuffle_seed"] + epoch)
    order = torch.randperm(n, generator=generator).tolist()
    start = slot * RECIPE["batch"]
    return order[start:start + RECIPE["batch"]]


def contract(validation):
    return dict(recipe=RECIPE, representation=representation(), train=fingerprint(RECORDS),
                validation=fingerprint(validation), torch=str(torch.__version__), python=platform.python_version(),
                implementation={name:sha256((HERE/name).read_bytes()).hexdigest()
                                for name in ("train_topics.py","topic_project.py")})


def train(until, resume):
    configure()
    validation = load_rows("topic-validation.json")
    identity = contract(validation)
    x, y = tensors(RECORDS)
    model = make_model()
    optimizer = torch.optim.SGD(model.parameters(), lr=RECIPE["lr"], momentum=RECIPE["momentum"], foreach=False)
    history, best, completed = [], None, 0
    if resume:
        saved = torch.load(resume, map_location="cpu", weights_only=True)
        if saved.get("kind") != "topic-resume-v1" or saved["contract"] != identity:
            raise ValueError("resume requires latest.pt from the same data, code, recipe and environment")
        completed, history, best = saved["step"], saved["history"], saved["best"]
        if len(history) != completed or history[-1]["step"] != completed:
            raise ValueError("inconsistent update history")
        model.load_state_dict(saved["model"])
        optimizer.load_state_dict(saved["optimizer"])
    if not completed < until <= RECIPE["steps"]:
        raise ValueError(f"end must be after step {completed} and at most {RECIPE['steps']}")
    # Training-set majority, with the earliest class ID breaking ties.
    baseline = max(range(len(CLASS_NAMES)), key=lambda k: sum(int(r[2] == k) for r in RECORDS))
    for step in range(completed+1, until+1):
        batch = batch_indices(step, len(RECORDS))
        model.train()
        optimizer.zero_grad(set_to_none=True)
        loss = F.cross_entropy(model(x[batch]), y[batch])
        loss.backward()
        optimizer.step()
        optimizer.zero_grad(set_to_none=True)
        valid = predictions(model, validation)
        history.append(dict(step=step, ids=[RECORDS[j][0] for j in batch], train_batch_loss=loss.item(),
                            valid_hits=valid["correct"], valid_count=valid["count"], valid_loss=valid["mean_loss"]))
        if best is None or valid["correct"] > best["validation"]["correct"]:
            best = dict(kind="selected-topic-model-v1", step=step, model=copy.deepcopy(model.state_dict()),
                        representation=representation(), validation=valid, rule=RECIPE["selection"],
                        majority_class=baseline, train_source=identity["train"], validation_source=identity["validation"])
    return dict(kind="topic-resume-v1", contract=identity, step=until, model=model.state_dict(),
                optimizer=optimizer.state_dict(), history=history, best=best)


def write_run(out, latest):
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise FileExistsError(out)
    with TemporaryDirectory(prefix=".topic-", dir=out.parent) as tmp:
        folder = Path(tmp) / "result"
        folder.mkdir()
        torch.save(latest, folder/"latest.pt")
        torch.save(latest["best"], folder/"best.pt")
        report = dict(contract=latest["contract"], last_step=latest["step"],
                      best_step=latest["best"]["step"], history=latest["history"])
        (folder/"history.json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
        folder.rename(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--until",type=int,default=RECIPE["steps"])
    parser.add_argument("--resume",type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose a new output directory")
    state = train(args.until,args.resume)
    write_run(args.out,state)
    print(json.dumps(dict(last_step=state["step"],best_step=state["best"]["step"],
                          validation_hits=state["best"]["validation"]["correct"])))
