"""Opt-in fixed-Qwen single/CUDA-DDP training. No automatic model download."""
from pathlib import Path
from datetime import timedelta
import argparse
import json
import os
import time
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
import torch
from torch.nn.parallel import DistributedDataParallel
from task_v1 import require
from public_protocol_v1 import ByteVocabulary
from public_model_v1 import build_model, optimizer_for
from public_io_v1 import contracts, verify_prepared, read_rows, common_identity, write_json, append_json
from public_evaluate_v1 import evaluate_sets
from public_engine_v1 import Runtime, run_training


def run(args):
    require(torch.cuda.is_available(), "CUDA required for public research; use the separately labeled CPU fixture checks")
    require(torch.cuda.is_bf16_supported(), "BF16-capable CUDA required by the frozen profile")
    rank, world, local = [int(os.environ.get(name, default)) for name, default in
                          [("RANK", "0"), ("WORLD_SIZE", "1"), ("LOCAL_RANK", "0")]]
    require(world in [1, 2, 4, 8] and 0 <= rank < world, "torchrun rank layout")
    torch.cuda.set_device(local)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(args.seed+rank)
    torch.cuda.manual_seed(args.seed+rank)
    plan, pipeline = contracts()
    require(args.seed in plan["seeds"] and args.learning_rate in plan[args.method+"_lrs"], "trial outside frozen grid")
    prepared = verify_prepared(args.prepared, args.prepared_sha)
    # Merely hash all files above. Only training/development rows are parsed in this entry.
    training = read_rows(prepared, "new-train")
    development = {role: read_rows(prepared, role) for role in pipeline["evaluation"]["roles_during_training"]}
    require(len(training) == 800, "fixed training size")
    output = Path(args.output)
    if world > 1:
        torch.distributed.init_process_group(backend="nccl", timeout=timedelta(minutes=30))
    runtime = Runtime(rank, world, f"cuda:{local}")
    owned = False
    try:
        if rank == 0:
            require(not output.exists(), "run output already exists")
            output.mkdir(parents=True)
            write_json(output/"entry.json", {"arguments": vars(args), "world_size": world,
                "scope": "attempt reserved before model loading; preflight errors remain on stderr"})
        runtime.barrier()
        owned = True
        devices = runtime.gather(torch.cuda.get_device_name(local))
        cohort = common_identity(args.prepared_sha, world, devices)
        identities = runtime.gather(cohort)
        require(all(item == cohort for item in identities), "ranks disagree on cohort identity")
        load_started = time.perf_counter()
        model, inventory = build_model(args.model_dir, args.method, args.seed)
        model.to(runtime.device)
        runtime.synchronize()
        load_seconds = runtime.gather(time.perf_counter()-load_started)
        if rank == 0:
            append_json(output/"entry-events.jsonl", {"phase": "model_load_and_transfer",
                                                     "seconds_per_rank": load_seconds})
        optimizer = optimizer_for(model, args.learning_rate, plan["optimizer"])
        wrapped = DistributedDataParallel(model, device_ids=[local], output_device=local,
            broadcast_buffers=False, find_unused_parameters=False) if world > 1 else model
        identity = {"schema": "lab122-public-trial-v1", "cohort": cohort,
                    "method": args.method, "seed": args.seed, "learning_rate": args.learning_rate,
                    "planned_steps": 150, "observe_steps": [0, 50, 100, 150], "train_rows": 800,
                    "optimizer": plan["optimizer"], "model_inventory": inventory}
        decoder = ByteVocabulary(args.model_dir) if rank == 0 else None
        def evaluate(plain, step, destination):
            return evaluate_sets(plain, development, decoder, runtime.device, destination,
                {"identity": identity, "step": step, "purpose": "development"}, maximum=64)
        result = run_training(wrapped, optimizer, training, identity, runtime, output, evaluate,
                              args.until, args.resume, args.resume_sha, entry_owned=True)
        if rank == 0:
            print(json.dumps(result))
    except Exception as error:
        # A torchrun rank failure must surface; the launcher terminates peers rather than inventing a completed run.
        if owned and not (output/f"entry-failure-rank-{rank}.json").exists():
            write_json(output/f"entry-failure-rank-{rank}.json", {"phase": "entry", "rank": rank,
                       "error": repr(error), "public_research_complete": False})
        raise
    else:
        if world > 1:
            torch.distributed.destroy_process_group()


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model-dir", required=True)
    p.add_argument("--prepared", required=True)
    p.add_argument("--prepared-sha", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--method", choices=["full", "lora"], required=True)
    p.add_argument("--learning-rate", type=float, required=True)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--until", type=int)
    p.add_argument("--resume")
    p.add_argument("--resume-sha")
    return p


if __name__ == "__main__":
    run(parser().parse_args())
