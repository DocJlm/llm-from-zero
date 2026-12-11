"""Two small CPU checks: positions left after shifting, and what survives a reload."""
import argparse
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
SFT = HERE.parent / "54-small-sft"


def targets(prompt, reply, width, end=None):
    if width < 1:
        raise ValueError("Need at least one input position.")
    answer = list(reply) + ([] if end is None else [end])
    ids = (list(prompt) + answer)[:width]
    labels = ([-100] * len(prompt) + answer)[:width]
    padding = width-len(ids)
    ids.extend([0] * padding)
    labels.extend([-100] * padding)
    scored = [(i, token) for i, token in enumerate(labels[1:]) if token != -100]
    return dict(ids=ids, labels=labels, scored=scored, before=sum(t != -100 for t in labels),
                after=len(scored), valid=bool(scored))


def dot(w, x):
    return sum(a*b for a, b in zip(w, x, strict=True))


def reload_demo(scale):
    x, w, a, b = [1, 2], [2, 3], [1, -1], 2
    delta = [scale*b*v for v in a]
    combined = [u+v for u, v in zip(w, delta, strict=True)]
    # A fresh object receives the combined weights but is wrongly told the adapter is still separate.
    ambiguous = json.loads(json.dumps(dict(w=combined, a=a, b=b, scale=scale)))
    wrong = dot(ambiguous["w"], x) + ambiguous["scale"]*ambiguous["b"]*dot(ambiguous["a"], x)
    # Store exactly the weights needed for deployment.
    safe = json.loads(json.dumps(dict(mode="merged_deployment", w=combined)))
    assert set(safe) == {"mode", "w"} and safe["mode"] == "merged_deployment"
    clean = dot(safe["w"], x)
    separate = dot(w, x) + scale*b*dot(a, x)
    assert clean == separate == 8-2*scale and wrong == 8-4*scale
    return dict(scale=scale, base=dot(w, x), delta=dot(delta, x), merged_weights=combined,
                separate=separate, restored=clean, duplicated=wrong)


def lab_check():
    import torch

    torch.set_num_threads(1)
    sys.path.insert(0, str(HERE))
    try:
        low = run_path(str(HERE/"adaptation.py"))
    finally:
        sys.path.pop(0)
    f = low["fixture"]()
    base = low["values"](f)
    scale = low["scales"](f)
    state = low["values"](f, "diagnostic")
    record = low["artifact"](state, scale, "merged_deployment", f)
    restored = low["restore"](json.loads(json.dumps(record)), base)
    reference = low["forward"](low["tensors"](state), scale)
    actual = low["forward"](low["tensors"](restored), scale)
    errors = [(a-b).abs().max().item() for a, b in zip(reference, actual, strict=True)]
    assert max(errors) < 1e-14
    try:
        low["restore"](record, base, adding_adapter=True)
    except ValueError as exc:
        assert "cannot add an adapter" in str(exc)
    else:
        raise AssertionError("Adding the same adapter again must fail")

    chat = run_path(str(SFT/"protocol.py"))
    data = json.loads((SFT/"data/dialogues.json").read_bytes())
    vocabulary = json.loads((SFT/"vocabulary.json").read_bytes())
    train = chat["make_samples"](data, vocabulary)["train"]
    groups = {"single": [], "double": []}
    by_turn = [0, 0]
    for row in train:
        # Place each answer at its actual offset. A second turn must not erase the first one.
        full = row["full_ids"]
        labels = [-100]*len(full)
        for turn, answer in enumerate(row["answers"]):
            start = len(answer["prompt"])
            gold = answer["gold_ids"]
            assert start > 0 and full[start-1] == chat["ASSISTANT"] and gold[-1] == chat["EOT"]
            assert full[start:start+len(gold)] == gold
            labels[start:start+len(gold)] = gold
            if len(row["answers"]) == 2:
                by_turn[turn] += len(gold)
        assert labels[1:] == row["assistant_only"] and full[:-1] == row["inputs"]
        count = sum(t != -100 for t in labels[1:])
        group = "single" if len(row["answers"]) == 1 else "double"
        if group == "single":
            answer, = row["answers"]
            demo = targets(answer["prompt"], answer["gold_ids"][:-1], len(full), end=chat["EOT"])
            assert demo["ids"] == full and demo["labels"] == labels and demo["after"] == count
        groups[group].append([row["id"], count])
    assert sum(by_turn) == sum(n for _, n in groups["double"])
    return dict(lab53_max_abs=errors, duplicate_refused=True, train=groups, double_by_turn=by_turn,
                targets={key:sum(n for _, n in group) for key, group in groups.items()})


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale", type=int, choices=[0, 1, 2], default=1)
    parser.add_argument("--width", type=int, choices=range(1, 6), default=5)
    parser.add_argument("--labs", action="store_true", help="Also verify the original Lab53/54 fixtures with PyTorch")
    args = parser.parse_args()
    report = dict(sequence=targets([1, 2], [3], args.width, end=4),
                  no_prompt=targets([], [3], 3), with_prompt=targets([1], [3], 3),
                  adapter=reload_demo(args.scale))
    if args.labs:
        report["fixtures"] = lab_check()
    print(json.dumps(report, indent=2))
