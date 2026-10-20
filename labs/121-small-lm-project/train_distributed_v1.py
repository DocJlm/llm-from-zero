"""Shared one-device/multi-device training entry with a small CPU Gloo verification profile."""
from pathlib import Path
from contextlib import nullcontext
import argparse
import datetime
import hashlib
import json
import math
import os
import platform
import random
import time
import numpy as np
import torch
import torch.distributed as dist
from torch.nn.parallel import DistributedDataParallel as DDP
from torch.nn import functional as F
from model_v1 import Decoder, expected_parameters
from prepare_v1 import load, need, evaluation_chunks
from train_v1 import HERE, sha, write_json, verify_prepared, read_stream, documents, build_optimizer, learning_rate, sample_batch

SOURCE_NAMES = ["train_distributed_v1.py", "train_v1.py", "model_v1.py", "prepare_v1.py",
                "profiles-v1.json", "training-contract-v1.json", "distributed-contract-v1.json"]


def tensor_digest(state):
    digest = hashlib.sha256()
    def visit(value):
        if isinstance(value, torch.Tensor):
            cpu = value.detach().cpu().contiguous()
            digest.update(str((str(cpu.dtype), tuple(cpu.shape))).encode())
            digest.update(cpu.numpy().tobytes())
        elif isinstance(value, dict):
            for key in sorted(value, key=str):
                digest.update(str(key).encode())
                visit(value[key])
        elif isinstance(value, (list, tuple)):
            for item in value:
                visit(item)
        else:
            digest.update(repr(value).encode())
    visit(state)
    return digest.hexdigest()


def gather(value, world):
    if world == 1:
        return [value]
    collected = [None] * world
    dist.all_gather_object(collected, value)
    return collected


def barrier(world):
    if world > 1:
        dist.barrier()


@torch.no_grad()
def validation_score(model, docs, context, device):
    was_training = model.training
    model.eval()
    byte_sum, eos_sum, byte_count, eos_count = 0., 0., 0, 0
    try:
        for doc in docs:
            for chunk in evaluation_chunks(doc["text"], context):
                logits = model(torch.tensor([chunk["x"]], dtype=torch.long, device=device))[0].double()
                labels = torch.tensor(chunk["y"], dtype=torch.long, device=device)
                nll = -F.log_softmax(logits, dim=-1).gather(1, labels[:, None])[:, 0]
                need(bool(torch.isfinite(nll).all()), "non-finite validation NLL")
                byte_mask, eos_mask = labels < 256, labels == 257
                need(bool((byte_mask | eos_mask).all()), "unexpected validation target")
                byte_sum += nll[byte_mask].sum().item()
                eos_sum += nll[eos_mask].sum().item()
                byte_count += int(byte_mask.sum())
                eos_count += int(eos_mask.sum())
    finally:
        model.train(was_training)
    need(byte_count == sum(len(d["text"].encode()) for d in docs) and eos_count == len(docs), "validation counts")
    need(byte_count > 0 and eos_count > 0, "empty validation")
    return {"byte_nll": byte_sum, "bytes": byte_count, "byte_bpb": byte_sum/(byte_count*math.log(2)),
            "eos_nll": eos_sum, "eos": eos_count, "eos_mean_nll": eos_sum/eos_count}


def resolve_profile(name, study_path, prepared_sha, purpose="engineering"):
    design = load((HERE/"profiles-v1.json").read_bytes())
    contract = load((HERE/"distributed-contract-v1.json").read_bytes())
    if name == "cpu_ddp_check":
        need(study_path is None and purpose == "engineering", "CPU check is engineering only")
        return contract["cpu_check"], design["optimizer"], None
    need(name in ["single_gpu_research", "four_gpu_research"], "unknown profile")
    need(purpose in ["engineering", "research"], "unknown execution purpose")
    if purpose == "engineering":
        need(study_path is None, "engineering window does not take a scientific study")
        return design["profiles"][name], design["optimizer"], None
    need(study_path is not None, "research requires frozen study material")
    raw = Path(study_path).read_bytes()
    study = load(raw)
    need(study["schema"] == "small-lm-public-study-material-v1", "study schema")
    need(study["prepared_manifest_sha256"] == prepared_sha, "study data identity mismatch")
    need(study["effect_comparison_enabled"] is True and study["arms_identical_token_streams"] is False,
         "deduplication comparison is degenerate; do not run effect study")
    need(study["source_lock_sha256"] == sha((HERE/"source-lock-v1.json").read_bytes()), "study source lock mismatch")
    return design["profiles"][name], design["optimizer"], sha(raw)


def verify_distinct_training_streams(prepared):
    need(sha((prepared/"train-retain.u16").read_bytes()) != sha((prepared/"train-dedup.u16").read_bytes()),
         "actual training streams are identical; effect study is degenerate")


def run(args):
    profile, optimizer_config, study_sha = resolve_profile(args.profile, args.study_material, args.expected_manifest_sha256, args.purpose)
    rank, world, local_rank = args.rank, args.world_size, args.local_rank
    need(world == profile["world_size"] and 0 <= rank < world, "profile/world/rank mismatch")
    need(args.condition in ["retain", "dedup"] and 0 <= args.seed < 2**31, "condition/seed")
    need(bool(args.resume) == bool(args.resume_sha256), "resume requires path and external SHA")
    need(not args.output.exists(), "output already exists")
    cpu = args.profile == "cpu_ddp_check"
    if not cpu and args.purpose == "engineering":
        need(args.stop_after is not None and 0 < args.stop_after <= 4, "GPU engineering requires explicit stop-after within 1..4")
    if not cpu:
        need(torch.cuda.is_available() and 0 <= local_rank < torch.cuda.device_count(), "CUDA device unavailable")
        need(world == 1 or dist.is_nccl_available(), "NCCL backend unavailable")
        os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
        torch.cuda.set_device(local_rank)
        torch.backends.cuda.matmul.allow_tf32 = False
        torch.backends.cudnn.allow_tf32 = False
        torch.backends.cudnn.benchmark = False
    device = torch.device("cpu" if cpu else f"cuda:{local_rank}")
    backend = "gloo" if cpu else "nccl"
    torch.set_num_threads(profile.get("threads", 1))
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(args.seed)
    random.seed(args.seed)
    prepared = verify_prepared(args.prepared, args.expected_manifest_sha256)
    if args.purpose == "research":
        verify_distinct_training_streams(prepared)
    if args.purpose == "engineering":
        need(all(d["provenance"] == "author_written_engineering_fixture" for d in documents(prepared, "train-dedup")),
             "engineering window uses original author fixture only")
    stream = read_stream(prepared, args.condition, profile["context"])
    need(profile["targets_per_update"] == world*profile["micro_batch_per_rank"]*profile["accumulation"]*profile["context"], "global target budget")
    identity = {"schema": "small-lm-distributed-identity-v1", "profile_name": args.profile, "profile": profile,
                "purpose": args.purpose,
                "optimizer": optimizer_config, "condition": args.condition, "seed": args.seed,
                "prepared_manifest_sha256": args.expected_manifest_sha256, "study_material_sha256": study_sha,
                "sources": {name: sha((HERE/name).read_bytes()) for name in SOURCE_NAMES},
                "world_size": world, "backend": backend if world > 1 else "single_device",
                "device_type": device.type, "python": platform.python_version(), "torch": str(torch.__version__),
                "numpy": np.__version__, "precision": "float32", "TF32": False,
                "threads": profile.get("threads", 1), "deterministic_algorithms": True,
                "cuda_toolkit": None if cpu else torch.version.cuda,
                "cublas_workspace_config": None if cpu else os.environ.get("CUBLAS_WORKSPACE_CONFIG")}
    model = Decoder(profile).to(device)
    need(sum(p.numel() for p in model.parameters()) == expected_parameters(profile), "parameter count")
    optimizer = build_optimizer(model, optimizer_config)
    sampler = torch.Generator().manual_seed(args.seed+1000003+1009*rank)
    saved = None
    completed, history, validation = 0, [], []
    if args.resume:
        need(sha(args.resume.read_bytes()) == args.resume_sha256, "checkpoint identity mismatch")
        saved = torch.load(args.resume, map_location="cpu", weights_only=True)
        need(saved.get("schema") == "small-lm-distributed-state-v1" and saved["identity"] == identity, "resume identity/full state mismatch")
        need(len(saved["ranks"]) == world and [r["rank"] for r in saved["ranks"]] == list(range(world)), "rank state layout")
        completed = saved["completed_updates"]
        need(saved["target_presentations"] == completed*profile["targets_per_update"], "checkpoint target count")
        model.load_state_dict(saved["model"])
        optimizer.load_state_dict(saved["optimizer"])
        history, validation = saved["history"], saved["validation"]
        need(len(history) == completed, "checkpoint history")
    target = profile["updates"] if args.stop_after is None else args.stop_after
    need(type(target) is int and 0 <= completed < target <= profile["updates"], "resume/stop must advance within budget")
    if world > 1:
        dist.init_process_group(backend, init_method=args.init_method, rank=rank, world_size=world,
                                timeout=datetime.timedelta(seconds=180 if cpu else 1800))
    try:
        # Each worker reaches group initialization before rank0 creates the output.
        if rank == 0:
            args.output.mkdir(parents=True, exist_ok=False)
            write_json(args.output/"identity.json", identity)
            (args.output/"source").mkdir()
            for name in SOURCE_NAMES:
                with (args.output/"source"/name).open("xb") as f:
                    f.write((HERE/name).read_bytes())
        barrier(world)
        wrapped = DDP(model, device_ids=None if cpu else [local_rank], broadcast_buffers=False) if world > 1 else model
        if saved:
            state = saved["ranks"][rank]
            torch.set_rng_state(state["torch_rng"])
            random.setstate(state["python_rng"])
            sampler.set_state(state["sampler_rng"])
            if not cpu:
                torch.cuda.set_rng_state(state["cuda_rng"], device)
        checkpoint_entries = []
        started = time.perf_counter()
        for update in range(completed+1, target+1):
            lr = learning_rate(update, profile, optimizer_config)
            for group in optimizer.param_groups:
                group["lr"] = lr
            local_loss, local_starts, local_batches = 0., [], []
            for micro in range(profile["accumulation"]):
                x, y, starts = sample_batch(stream, profile, sampler)
                local_starts.append(starts)
                if cpu and update == 1:
                    local_batches.append((x, y))
                context = wrapped.no_sync() if world > 1 and micro < profile["accumulation"]-1 else nullcontext()
                with context:
                    loss = F.cross_entropy(wrapped(x.to(device)).reshape(-1, 259), y.to(device).reshape(-1))
                    need(bool(torch.isfinite(loss)), "non-finite training loss")
                    (loss/profile["accumulation"]).backward()
                local_loss += loss.item()/profile["accumulation"]
            if cpu and update == 1:
                batches = gather(local_batches, world)
                if rank == 0:
                    # Construction must not change the training random stream.
                    with torch.random.fork_rng(devices=[]):
                        reference = Decoder(profile)
                    reference.load_state_dict(model.state_dict())
                    xs = torch.cat([x for batch in batches for x, _ in batch])
                    ys = torch.cat([y for batch in batches for _, y in batch])
                    F.cross_entropy(reference(xs).reshape(-1, 259), ys.reshape(-1)).backward()
                    differences = {name: (p.grad-rp.grad).abs().max().item()
                                   for (name, p), (_, rp) in zip(model.named_parameters(), reference.named_parameters(), strict=True)}
                    passed = all(torch.allclose(p.grad, rp.grad, atol=2e-6, rtol=2e-5)
                                 for p, rp in zip(model.parameters(), reference.parameters(), strict=True))
                    write_json(args.output/"first-gradient-reference.json",
                               {"passed": passed, "global_targets": ys.numel(), "per_parameter_max_abs": differences,
                                "atol": 2e-6, "rtol": 2e-5, "scope": "same examples concatenated in an unwrapped decoder before clipping"})
                    need(passed, "DDP/global-batch gradient mismatch")
                barrier(world)
            norm = torch.nn.utils.clip_grad_norm_(model.parameters(), optimizer_config["clip_grad_norm"], error_if_nonfinite=True)
            optimizer.step()
            optimizer.zero_grad(set_to_none=True)
            need(all(bool(torch.isfinite(p).all()) for p in model.parameters()), "non-finite model")
            rank_losses = gather(local_loss, world)
            rank_starts = gather(local_starts, world)
            history.append({"update": update, "lr": lr, "train_mean_nll": sum(rank_losses)/world,
                            "rank_mean_nll": rank_losses, "window_starts_by_rank": rank_starts,
                            "grad_norm_before_clip": float(norm), "target_presentations": update*profile["targets_per_update"]})
            if update % profile["validation_interval"] == 0:
                score = validation_score(model, documents(prepared, "validation"), profile["context"], device) if rank == 0 else None
                validation.append({"update": update, "score": gather(score, world)[0]})
            if update % profile["checkpoint_interval"] == 0 or update == target:
                local_state = {"rank": rank, "torch_rng": torch.get_rng_state(), "python_rng": random.getstate(),
                               "sampler_rng": sampler.get_state(), "cuda_rng": None if cpu else torch.cuda.get_rng_state(device),
                               "model_digest": tensor_digest(model.state_dict()), "optimizer_digest": tensor_digest(optimizer.state_dict())}
                rank_states = gather(local_state, world)
                need(len({r["model_digest"] for r in rank_states}) == 1 and len({r["optimizer_digest"] for r in rank_states}) == 1,
                     "ranks have different model or optimizer states")
                if rank == 0:
                    state = {"schema": "small-lm-distributed-state-v1", "identity": identity,
                             "model": {k: v.detach().cpu() for k, v in model.state_dict().items()},
                             "optimizer": optimizer.state_dict(), "completed_updates": update,
                             "target_presentations": update*profile["targets_per_update"],
                             "history": history, "validation": validation, "ranks": rank_states}
                    path = args.output/f"checkpoint-{update:06d}.pt"
                    with path.open("xb") as f:
                        torch.save(state, f)
                    entry = {"file": path.name, "bytes": path.stat().st_size, "sha256": sha(path.read_bytes()), "completed_updates": update}
                    write_json(path.with_suffix(".json"), entry)
                    checkpoint_entries.append(entry)
                barrier(world)
        if not cpu:
            torch.cuda.synchronize(device)
        wall_times = gather(time.perf_counter()-started, world)
        if rank == 0:
            report = {"schema": "small-lm-distributed-run-v1", "identity": identity, "completed_updates": target,
                      "start_update": completed, "new_updates": target-completed,
                      "new_target_presentations": (target-completed)*profile["targets_per_update"],
                      "history": history, "validation": validation, "checkpoints": checkpoint_entries,
                      "segment_seconds_by_rank": wall_times, "timing_scope": "includes scoring, rank checks, serialization and synchronization",
                      "confirmation_scored": False, "GPU_used": not cpu, "scientific_effect_claim": False,
                      "energy_and_currency_cost": None}
            write_json(args.output/"run.json", report)
            print(json.dumps({"completed_updates": target, "new_updates": target-completed, "world_size": world}), flush=True)
        barrier(world)
    finally:
        if dist.is_initialized():
            dist.destroy_process_group()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--profile", required=True, choices=["cpu_ddp_check", "single_gpu_research", "four_gpu_research"])
    p.add_argument("--purpose", choices=["engineering", "research"], default="engineering")
    p.add_argument("--prepared", type=Path, required=True)
    p.add_argument("--expected-manifest-sha256", required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--condition", choices=["retain", "dedup"], default="retain")
    p.add_argument("--seed", type=int, default=17)
    p.add_argument("--stop-after", type=int)
    p.add_argument("--study-material", type=Path)
    p.add_argument("--resume", type=Path)
    p.add_argument("--resume-sha256")
    p.add_argument("--rank", type=int, default=int(os.environ.get("RANK", "0")))
    p.add_argument("--world-size", type=int, default=int(os.environ.get("WORLD_SIZE", "1")))
    p.add_argument("--local-rank", "--local_rank", type=int, default=int(os.environ.get("LOCAL_RANK", "0")))
    p.add_argument("--init-method", default="env://")
    run(p.parse_args())


if __name__ == "__main__":
    main()
