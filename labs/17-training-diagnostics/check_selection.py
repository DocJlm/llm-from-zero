"""Verify a topic project run and demonstrate how saved views differ from independent weights."""
import argparse
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path

import torch
from torch.nn import functional as F

from topic_project import fingerprint, load_rows, predictions, representation, tensors
from train_topics import RECIPE, batch_indices, contract
from training_diagnostics import CLASS_NAMES, RECORDS, TopicMLP, configure, make_model


def require(condition, message):
    if not condition:
        raise ValueError(message)


def compare(expected, actual, field):
    """Check each tensor and scalar, including buffers and optimizer slots."""
    require(type(expected) is type(actual), f"{field}: different types")
    if isinstance(expected, torch.Tensor):
        require(expected.shape == actual.shape, f"{field}: shape differs from replay")
        require(expected.dtype == actual.dtype, f"{field}: dtype differs from replay")
        require(torch.equal(expected, actual), f"{field}: tensor differs from replay")
    elif isinstance(expected, dict):
        require(expected.keys() == actual.keys(), f"{field}: different fields")
        for k,v in expected.items():
            compare(v, actual[k], f"{field}.{k}")
    elif isinstance(expected, (list, tuple)):
        require(len(expected) == len(actual), f"{field}: different lengths")
        for j,v in enumerate(expected):
            compare(v, actual[j], f"{field}[{j}]")
    else:
        require(expected == actual, f"{field}: value differs from replay")


def round_trip(state):
    f = BytesIO()
    torch.save(state, f)
    f.seek(0)
    return torch.load(f, map_location="cpu", weights_only=True)


def simulate(stop, validation):
    """Run the steps again, recording three ways to keep the selected model."""
    model = make_model()
    check = TopicMLP()
    opt = torch.optim.SGD(model.parameters(), lr=RECIPE["lr"], momentum=RECIPE["momentum"], foreach=False)
    x, y = tensors(RECORDS)
    history, trace = [], []
    winner = None
    names = [name for name, _ in model.named_parameters()]
    for step in range(1, stop+1):
        indexes = batch_indices(step, len(RECORDS))
        model.train()
        opt.zero_grad(set_to_none=True)
        loss = F.cross_entropy(model(x[indexes]), y[indexes])
        loss.backward()
        opt.step()
        opt.zero_grad(set_to_none=True)
        result = predictions(model, validation)
        history.append(dict(step=step, ids=[RECORDS[i][0] for i in indexes], train_batch_loss=loss.item(),
                            valid_hits=result["correct"], valid_count=result["count"], valid_loss=result["mean_loss"]))

        if winner is None or result["correct"] > winner["correct"]:
            selected, winner = step, result
            live = model.state_dict()            # May change on later optimizer updates.
            frozen = deepcopy(live)              # Owns independent tensors.
            immediate = round_trip(live)         # Save now, before the next update.

        delayed = round_trip(live)               # What would get written at this step?
        compare(immediate, frozen, "saved immediately")
        compare(model.state_dict(), delayed, "delayed write")
        check.load_state_dict(delayed)
        compare(result, predictions(check, validation), "delayed score")
        check.load_state_dict(frozen)
        compare(winner, predictions(check, validation), "frozen score")
        changed = sum(int((delayed[k] != frozen[k]).sum()) for k in names)
        biggest = max((delayed[k] - frozen[k]).abs().max().item() for k in names)
        trace.append(dict(step=step, selected=selected, changed=changed, max_abs=biggest))
    majority = max(range(len(CLASS_NAMES)), key=lambda k: sum(row[2]==k for row in RECORDS))
    best = dict(kind="selected-topic-model-v1", step=selected, model=frozen,
                representation=representation(), validation=winner, rule=RECIPE["selection"],
                majority_class=majority, train_source=fingerprint(RECORDS), validation_source=fingerprint(validation))
    expected = dict(kind="topic-resume-v1", contract=contract(validation), step=stop, model=model.state_dict(),
                    optimizer=opt.state_dict(), history=history, best=best)
    return expected, trace


def inspect_run(directory, show_trace=False):
    configure()
    report = json.loads((directory/"history.json").read_bytes())
    stop = report["last_step"]
    require(type(stop) is int and 1 <= stop <= RECIPE["steps"], "invalid last step")
    validation = load_rows("topic-validation.json")
    # The contract contains tuples. JSON serializes them as lists.
    compare(json.loads(json.dumps(contract(validation))), report["contract"], "history.json.contract")
    expected, trace = simulate(stop, validation)
    chosen = expected["best"]
    compare(chosen["step"], report["best_step"], "history.json.best_step")
    compare(expected["history"], report["history"], "history.json.history")
    for name, reference in (("best.pt",chosen), ("latest.pt",expected)):
        saved = torch.load(directory/name, map_location="cpu", weights_only=True)
        compare(reference, saved, name)
    now = expected["history"][-1]
    output = dict(verified=True, selected=chosen["step"], last=stop, validation_size=len(validation),
                  selected_hits=chosen["validation"]["correct"], selected_loss=chosen["validation"]["mean_loss"],
                  delayed_hits=now["valid_hits"], delayed_loss=now["valid_loss"],
                  parameters=sum(p.numel() for p in TopicMLP().parameters()),
                  changed=trace[-1]["changed"], max_abs=trace[-1]["max_abs"])
    if show_trace:
        output["trace"] = trace
    return output


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Your own run directory containing history.json, best.pt and latest.pt")
    parser.add_argument("--trace", action="store_true", help="Show one comparison per completed optimizer step")
    args = parser.parse_args()
    try:
        print(json.dumps(inspect_run(args.directory,args.trace),ensure_ascii=False,indent=2,allow_nan=False))
    except (ValueError,KeyError,TypeError,OSError) as error:
        parser.exit(1, f"检查未通过。{error}\n")
