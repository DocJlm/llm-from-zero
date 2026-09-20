"""Run fixed CPU arithmetic. Default stdout only; --output refuses existing paths."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import torch
from mechanisms import FixedQueue, fixture, surrogate
from oracle import scalar, queue_oracle

BASE = Path(__file__).resolve().parent
SOURCE_NAMES = ["config.json", "mechanisms.py", "oracle.py", "run.py", "requirements.txt"]


def source_hashes():
    return {name: hashlib.sha256((BASE/name).read_bytes()).hexdigest() for name in SOURCE_NAMES}


def observe(config):
    torch.set_num_threads(1)
    args = fixture(config)
    options = {"cap": config["importance_cap"], "lower": config["clip_lower"], "higher": config["clip_higher"]}
    comparisons = {}
    for mode in ("correct", "collapsed_ratio", "uncapped_old_ratio"):
        logits = args[0].detach().clone().requires_grad_()
        loss, details = surrogate(logits, *args[1:], mode=mode, **options)
        grad = torch.autograd.grad(loss, logits)[0]
        comparisons[mode] = {"loss": loss.item(), "gradient": grad.tolist(),
            "row_gradient_sums": grad.sum(1).tolist(),
            "details": {k: v.detach().tolist() if isinstance(v, torch.Tensor) else v for k,v in details.items()},
            "scalar_oracle": scalar(config, mode)}
    logs = args[0].detach().clone().requires_grad_()
    _, details = surrogate(logs, *args[1:], **options)
    row_loss = -(details["token_objective"]*args[4]).sum(1)/args[4].sum(1)
    response_average = row_loss.mean()
    response_grad = torch.autograd.grad(response_average, logs)[0]
    micro = {}
    for correct in (True, False):
        logs = args[0].detach().clone().requires_grad_()
        parts = []
        for ids in config["microbatch_rows"]:
            loss, d = surrogate(logs[ids], *(a[ids] for a in args[1:]), **options)
            weight = d["valid_targets"]/int(args[4].sum()) if correct else 1/len(config["microbatch_rows"])
            parts.append(loss*weight)
        loss = sum(parts)
        grad = torch.autograd.grad(loss, logs)[0]
        micro["target_weighted" if correct else "wrong_equal_means"] = {
            "loss": loss.item(), "gradient": grad.tolist()}
    zero_logs = args[0].detach().repeat(3,1).requires_grad_()
    zero_adv = torch.cat([args[3], torch.zeros_like(args[3]), torch.zeros_like(args[3])])
    zero_loss, _ = surrogate(zero_logs, args[1].repeat(3,1), args[2].repeat(3,1), zero_adv, args[4].repeat(3,1), **options)
    zero_grad = torch.autograd.grad(zero_loss, zero_logs)[0]
    queue = FixedQueue(config["queue"], config["queue_batch_groups"])
    events = []
    while (event := queue.advance()) is not None:
        events.append(event)
    interrupted = FixedQueue(config["queue"], config["queue_batch_groups"])
    prefix = [interrupted.advance() for _ in range(config["queue_checkpoint_after"])]
    snapshot = json.loads(json.dumps(interrupted.snapshot()))
    resumed = FixedQueue(config["queue"], config["queue_batch_groups"], snapshot)
    continued = []
    while (event := resumed.advance()) is not None:
        continued.append(event)
    return {"comparisons": comparisons,
        "response_average": {"loss": response_average.item(), "gradient": response_grad.tolist()},
        "microbatches": micro,
        "zero_signal_groups": {"loss_with_two_zero_groups": zero_loss.item(),
            "all_gradient": zero_grad.tolist(), "total_targets": int(args[4].sum())*3,
            "signal_targets": int(args[4].sum()),
            "explanation": "all-wrong and all-correct groups both have zero centered advantage"},
        "queue": {"events": events, "checkpoint": snapshot, "restored_events": prefix+continued,
            "final_state": queue.snapshot(), "restored_final_state": resumed.snapshot(),
            "finish": queue.finish(), "independent_oracle": queue_oracle(config["queue"], config["queue_batch_groups"])}}


def report():
    config = json.loads((BASE/"config.json").read_text(encoding="utf8"))
    return {"schema": 1, "scope": config["scope"], "config": config,
            "environment": {"python": sys.version.split()[0], "torch": str(torch.__version__), "device": "cpu", "dtype": "float64"},
            "source_sha256": source_hashes(), "results": observe(config)}


def save(value, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    for name, content in (("report.json", value), ("queue-checkpoint.json", value["results"]["queue"]["checkpoint"])):
        with (directory/name).open("x", encoding="utf8") as handle:
            json.dump(content, handle, ensure_ascii=False, indent=2, allow_nan=False)
            handle.write("\n")
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.iterdir() if p.is_file()}
    with (directory/"sha256.json").open("x", encoding="utf8") as handle:
        json.dump(hashes, handle, indent=2)
        handle.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        value = report()
        if args.output:
            save(value, args.output)
            print(f"Saved new report: {args.output / 'report.json'}")
        else:
            print(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, OSError) as error:
        parser.exit(2, f"error: {error}\n")
