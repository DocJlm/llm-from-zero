"""Run the bounded CPU engineering profile and save auditable full-state checkpoints."""
from pathlib import Path
from array import array
import argparse
import hashlib
import json
import math
import platform
import random
import sys
import time
import torch
from torch.nn import functional as F
from model_v1 import Decoder, expected_parameters
from prepare_v1 import inside, load, dump, evaluation_chunks, need

HERE = Path(__file__).resolve().parent
SOURCE_NAMES = ["train_v1.py", "model_v1.py", "prepare_v1.py"]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def write_json(path, value):
    with Path(path).open("xb") as f:
        f.write(dump(value))


def verify_prepared(prepared, expected_sha):
    prepared = Path(prepared).resolve()
    raw = (prepared / "manifest.json").read_bytes()
    need(sha(raw) == expected_sha, "prepared manifest identity mismatch")
    manifest = load(raw)
    names = [row["path"] for row in manifest["files"]]
    expected = {name + suffix for name in ["train-retain", "train-dedup", "validation", "test"]
                for suffix in [".jsonl", ".u16", "-offsets.json"]} | {"report.json", "tokenizer.json"}
    need(len(names) == len(set(names)) and set(names) == expected, "prepared manifest members")
    need({p.name for p in prepared.iterdir()} == expected | {"manifest.json"}, "prepared directory members")
    for row in manifest["files"]:
        data = inside(prepared, row["path"]).read_bytes()
        need(len(data) == row["bytes"] and sha(data) == row["sha256"], "prepared member identity mismatch")
    token = load((prepared / "tokenizer.json").read_bytes())
    need([token[k] for k in ["vocab_size", "bos", "eos", "pad"]] == [259, 256, 257, 258], "tokenizer mismatch")
    return prepared


def documents(prepared, role):
    need(role in ["train-dedup", "validation", "test"], "unknown document role")
    return [load(line) for line in (prepared / (role + ".jsonl")).read_bytes().splitlines()]


def read_stream(prepared, condition, context):
    need(condition in ["retain", "dedup"], "unknown condition")
    values = array("H")
    need(values.itemsize == 2, "uint16 storage unavailable")
    values.frombytes((prepared / ("train-" + condition + ".u16")).read_bytes())
    if sys.byteorder != "little":
        values.byteswap()
    need(len(values) > context and all(0 <= x <= 257 for x in values), "invalid training stream")
    return torch.tensor(values, dtype=torch.long)


def learning_rate(update, profile, optimizer_config):
    n, warmup = profile["updates"], profile["warmup_updates"]
    need(type(update) is int and 1 <= update <= n, "update outside declared schedule")
    maximum, minimum = optimizer_config["learning_rate"], profile["minimum_lr"]
    if update <= warmup:
        return maximum * update / warmup
    return minimum + (maximum-minimum) * (1 + math.cos(math.pi*(update-warmup)/(n-warmup))) / 2


def sample_batch(stream, profile, generator):
    length = profile["context"]
    starts = torch.randint(len(stream)-length, (profile["micro_batch_per_rank"],), generator=generator)
    x = torch.stack([stream[int(i):int(i)+length] for i in starts])
    y = torch.stack([stream[int(i)+1:int(i)+length+1] for i in starts])
    return x, y, starts.tolist()


def build_optimizer(model, config):
    # named_parameters removes shared parameters; the tied output has no second module.
    decay, other = [], []
    for _, parameter in model.named_parameters():
        (decay if parameter.ndim >= 2 else other).append(parameter)
    return torch.optim.AdamW(
        [{"params": decay, "weight_decay": config["weight_decay"]},
         {"params": other, "weight_decay": 0.0}],
        lr=config["learning_rate"], betas=tuple(config["betas"]), eps=config["eps"],
        foreach=False, fused=False,
    )


@torch.no_grad()
def evaluate(model, docs, context):
    training = model.training
    model.eval()
    byte_nll, eos_nll, byte_count, eos_count = 0.0, 0.0, 0, 0
    per_document = []
    try:
        for doc in docs:
            bn, en, bc, ec = 0.0, 0.0, 0, 0
            for chunk in evaluation_chunks(doc["text"], context):
                logits = model(torch.tensor([chunk["x"]], dtype=torch.long))[0].to(torch.float64)
                need(bool(torch.isfinite(logits).all()), "non-finite evaluation logits")
                labels = torch.tensor(chunk["y"], dtype=torch.long)
                nll = -F.log_softmax(logits, dim=-1).gather(1, labels[:, None])[:, 0]
                byte_mask, eos_mask = labels < 256, labels == 257
                need(bool((byte_mask | eos_mask).all()), "unexpected evaluation target")
                bn += nll[byte_mask].sum().item()
                en += nll[eos_mask].sum().item()
                bc += int(byte_mask.sum())
                ec += int(eos_mask.sum())
            need(bc == len(doc["text"].encode("utf-8")) and ec == 1, "evaluation target count")
            per_document.append({"id": doc["id"], "byte_nll": bn, "eos_nll": en, "bytes": bc, "eos": ec})
            byte_nll += bn
            eos_nll += en
            byte_count += bc
            eos_count += ec
    finally:
        model.train(training)
    need(byte_count > 0 and eos_count > 0, "empty evaluation")
    return {"byte_nll": byte_nll, "bytes": byte_count, "byte_bpb": byte_nll/(byte_count*math.log(2)),
            "eos_nll": eos_nll, "eos": eos_count, "eos_mean_nll": eos_nll/eos_count, "documents": per_document}


def baseline_scores(train_docs, eval_docs):
    counts = [0] * 259
    for doc in train_docs:
        for token in [*doc["text"].encode("utf-8"), 257]:
            counts[token] += 1
    denominator = sum(counts) + 259
    result = {}
    for name, probabilities in [
        ("uniform259", [1/259]*259),
        ("shared_canonical_add_one", [(count+1)/denominator for count in counts]),
    ]:
        byte_nll = math.fsum(-math.log(probabilities[token])
                            for doc in eval_docs for token in doc["text"].encode("utf-8"))
        byte_count = sum(len(doc["text"].encode("utf-8")) for doc in eval_docs)
        need(byte_count > 0 and len(eval_docs) > 0, "empty baseline evaluation")
        result[name] = {"byte_nll": byte_nll, "bytes": byte_count,
                        "byte_bpb": byte_nll/(byte_count*math.log(2)),
                        "eos_mean_nll": -math.log(probabilities[257])}
    result["estimator"] = {"counts": counts, "denominator": denominator, "alpha": 1, "classes": 259}
    return result


def configure(prepared_sha, profile_name, condition, seed):
    config = load((HERE / "profiles-v1.json").read_bytes())
    need(profile_name == "cpu_mechanism", "GPU/DDP execution entry remains pending")
    need(type(seed) is int and 0 <= seed < 2**31, "seed range")
    profile = config["profiles"][profile_name]
    need(profile["world_size"] == 1 and profile["precision"] == "float32", "CPU profile layout")
    need(profile["targets_per_update"] == profile["context"]*profile["micro_batch_per_rank"]*profile["accumulation"], "target budget")
    need(profile["target_presentations"] == profile["targets_per_update"]*profile["updates"], "total target budget")
    identity = {"schema": "small-lm-run-identity-v1", "prepared_manifest_sha256": prepared_sha,
                "profiles_sha256": sha((HERE/"profiles-v1.json").read_bytes()),
                "contract_sha256": sha((HERE/"training-contract-v1.json").read_bytes()),
                "sources": {name: sha((HERE/name).read_bytes()) for name in SOURCE_NAMES},
                "profile_name": profile_name, "profile": profile, "optimizer": config["optimizer"],
                "architecture": config["architecture"], "condition": condition, "seed": seed,
                "python": platform.python_version(), "torch": str(torch.__version__),
                "device": "cpu", "threads": profile["threads"], "deterministic_algorithms": True}
    return identity


def checkpoint_load(path, expected_sha, identity):
    path = Path(path)
    need(expected_sha and sha(path.read_bytes()) == expected_sha, "checkpoint identity mismatch")
    value = torch.load(path, map_location="cpu", weights_only=True)
    need(type(value) is dict and value.get("schema") == "small-lm-full-state-v1", "full training state required")
    required = {"identity", "model", "optimizer", "completed_updates", "target_presentations",
                "history", "validation", "torch_rng", "python_rng", "sampler_rng"}
    need(required.issubset(value), "incomplete training state")
    need(value["identity"] == identity, "resume data/config/code/environment identity mismatch")
    step = value["completed_updates"]
    profile = identity["profile"]
    need(type(step) is int and 0 < step <= profile["updates"], "invalid completed updates")
    need(value["target_presentations"] == step*profile["targets_per_update"], "checkpoint target count")
    need(len(value["history"]) == step and [r["update"] for r in value["history"]] == list(range(1, step+1)), "checkpoint history")
    need(all(bool(torch.isfinite(t).all()) for t in value["model"].values()), "non-finite checkpoint model")
    return value


def run(prepared, expected_manifest_sha, output, condition="retain", seed=17,
        profile_name="cpu_mechanism", stop_after=None, resume=None, resume_sha=None):
    output = Path(output)
    need(not output.exists(), "output already exists")
    need(bool(resume) == bool(resume_sha), "resume requires path and separately saved SHA")
    prepared = verify_prepared(prepared, expected_manifest_sha)
    identity = configure(expected_manifest_sha, profile_name, condition, seed)
    profile, optimizer_config = identity["profile"], identity["optimizer"]
    target = profile["updates"] if stop_after is None else stop_after
    need(type(target) is int and 0 < target <= profile["updates"], "stop outside planned budget")
    torch.set_num_threads(profile["threads"])
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(seed)
    random.seed(seed)
    stream = read_stream(prepared, condition, profile["context"])
    model = Decoder(profile)
    need(sum(p.numel() for p in model.parameters()) == expected_parameters(profile), "parameter formula mismatch")
    optimizer = build_optimizer(model, optimizer_config)
    sampler = torch.Generator(device="cpu").manual_seed(seed+1000003)
    history, validation, completed = [], [], 0
    parent = None
    if resume is not None:
        saved = checkpoint_load(resume, resume_sha, identity)
        completed = saved["completed_updates"]
        model.load_state_dict(saved["model"], strict=True)
        optimizer.load_state_dict(saved["optimizer"])
        torch.set_rng_state(saved["torch_rng"])
        random.setstate(saved["python_rng"])
        sampler.set_state(saved["sampler_rng"])
        history, validation = saved["history"], saved["validation"]
        parent = {"sha256": resume_sha, "completed_updates": completed}
    need(target > completed, "resume must advance completed updates")
    output.mkdir(parents=True, exist_ok=False)
    write_json(output/"identity.json", identity)
    source_dir = output/"source"
    source_dir.mkdir()
    for name in [*SOURCE_NAMES, "profiles-v1.json", "training-contract-v1.json"]:
        with (source_dir/name).open("xb") as f:
            f.write((HERE/name).read_bytes())
    initial = {name: p.detach().clone() for name, p in model.named_parameters()}
    started = time.perf_counter()
    checkpoints = []
    model.train()
    for update in range(completed+1, target+1):
        lr = learning_rate(update, profile, optimizer_config)
        for group in optimizer.param_groups:
            group["lr"] = lr
        loss_sum, sampled = 0.0, []
        for _ in range(profile["accumulation"]):
            x, y, starts = sample_batch(stream, profile, sampler)
            loss = F.cross_entropy(model(x).reshape(-1, 259), y.reshape(-1))
            need(bool(torch.isfinite(loss)), "non-finite train loss")
            (loss/profile["accumulation"]).backward()
            loss_sum += loss.item()/profile["accumulation"]
            sampled.append(starts)
        norm = torch.nn.utils.clip_grad_norm_(model.parameters(), optimizer_config["clip_grad_norm"], error_if_nonfinite=True)
        optimizer.step()
        optimizer.zero_grad(set_to_none=True)
        need(all(bool(torch.isfinite(p).all()) for p in model.parameters()), "non-finite model parameters")
        history.append({"update": update, "target_presentations": update*profile["targets_per_update"],
                        "train_mean_nll": loss_sum, "grad_norm_before_clip": float(norm), "lr": lr, "window_starts": sampled})
        if update % profile["validation_interval"] == 0:
            validation.append({"update": update, "score": evaluate(model, documents(prepared, "validation"), profile["context"])})
        if update % profile["checkpoint_interval"] == 0 or update == target:
            state = {"schema": "small-lm-full-state-v1", "identity": identity,
                     "model": model.state_dict(), "optimizer": optimizer.state_dict(),
                     "completed_updates": update, "target_presentations": update*profile["targets_per_update"],
                     "history": history, "validation": validation,
                     "torch_rng": torch.get_rng_state(), "python_rng": random.getstate(), "sampler_rng": sampler.get_state()}
            path = output/f"checkpoint-{update:06d}.pt"
            with path.open("xb") as f:
                torch.save(state, f)
            entry = {"file": path.name, "bytes": path.stat().st_size, "sha256": sha(path.read_bytes()), "completed_updates": update}
            write_json(path.with_suffix(".json"), entry)
            checkpoints.append(entry)
    delta = max((p.detach()-initial[name]).abs().max().item() for name, p in model.named_parameters())
    report = {"schema": "small-lm-cpu-run-v1", "scope": "author fixture CPU engineering; not a scientific effect estimate",
              "identity": identity, "start_update": completed, "completed_updates": target,
              "target_presentations": target*profile["targets_per_update"], "new_updates": target-completed,
              "new_target_presentations": (target-completed)*profile["targets_per_update"], "parent_checkpoint": parent,
              "parameters": sum(p.numel() for p in model.parameters()), "parameter_max_delta_this_segment": delta,
              "history": history, "validation": validation, "checkpoints": checkpoints,
              "segment_seconds_including_validation_and_checkpoint_io": time.perf_counter()-started,
              "scientific_results": False, "confirmation_scored": False, "GPU_used": False,
              "energy_and_currency_cost": None}
    write_json(output/"run.json", report)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prepared", required=True, type=Path)
    p.add_argument("--expected-manifest-sha256", required=True)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--condition", choices=["retain", "dedup"], default="retain")
    p.add_argument("--seed", type=int, default=17)
    p.add_argument("--stop-after", type=int)
    p.add_argument("--resume", type=Path)
    p.add_argument("--resume-sha256")
    args = p.parse_args()
    report = run(args.prepared, args.expected_manifest_sha256, args.output, args.condition, args.seed,
                 stop_after=args.stop_after, resume=args.resume, resume_sha=args.resume_sha256)
    print(json.dumps({k: report[k] for k in ["completed_updates", "new_updates", "parameters", "scientific_results"]}))


if __name__ == "__main__":
    main()
