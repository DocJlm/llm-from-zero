"""Two fixed CPU DDP updates, or standard-library-only saved-value verification."""

import argparse
from contextlib import nullcontext
from datetime import timedelta
import hashlib
import importlib.util
import json
import math
import multiprocessing as mp
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import platform
import sys
import tempfile
import time
import traceback


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CONFIG_SHA = "7ce8d2c30cfb88057372c847b7efc1e38bc75296314d6fdb72daec99c68a8c06"
SOURCES = [f"labs/72-data-parallel-training/{name}" for name in ("model.py", "run_lab.py", "config.json")]
CONTRACTS = {
    "notes": ("training-systems-ddp-notes.md", "4b142cc30a4b81326e195aa373e4e7502c62bf0e74552ae5608515efd6a97531"),
    "design": ("training-systems-ddp-design.md", "d05e81de885c8d40402a74fa0bc8deadf77351025ff4cf121d5b0d95d44a48a1"),
    "fixture": ("training-systems-ddp-design.json", "c7f1863fa5b26b1a8fc7e5906074f43870a8baa013c30747d1c44c424d7ba2e5"),
    "execution": ("training-systems-ddp-execution-design.md", "140c3f82e9d92f1411f26ca12f6a91af6280e9a176dadca5f393116884604146"),
    "review": ("training-systems-ddp-independent-design-review.md", "adcfe97e24920a147bdd5ed37c7a89e663a880eaa71d292523fb44dbcdb93955")
}
METRICS = ("forward", "backward", "optimizer_step", "model_construction", "ddp_construction",
           "denominator_allreduce", "group_init", "ce_positions", "valid_targets")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def identity(path, label):
    return {"path": label, "bytes": path.stat().st_size, "sha256": sha(path)}


def read_json(path):
    def invalid(value):
        raise ValueError(f"non-standard JSON constant: {value}")
    return json.loads(path.read_text(encoding="utf-8"), parse_constant=invalid)


def write_json(path, value, exclusive=False):
    require(not exclusive or not path.exists(), f"refusing to replace completed case: {path}")
    data = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(data, encoding="utf-8", newline="\n")
    os.replace(temporary, path)


def finite_tree(value):
    if isinstance(value, float):
        require(math.isfinite(value), "non-finite saved scalar")
    elif isinstance(value, list):
        for item in value:
            finite_tree(item)
    elif isinstance(value, dict):
        for item in value.values():
            finite_tree(item)


def config():
    require(sha(HERE / "config.json") == CONFIG_SHA, "fixed config bytes changed")
    return read_json(HERE / "config.json")


def source_manifest():
    contracts = {}
    for name, (filename, expected) in CONTRACTS.items():
        label = "research/reading/" + filename
        item = identity(ROOT / label, label)
        require(item["sha256"] == expected, f"contract changed: {name}")
        contracts[name] = item
    return {"schema": "ddp72-sources-v1", "sources": [identity(ROOT / p, p) for p in SOURCES],
            "contracts": contracts}


def failure(error):
    return {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}


def new_progress(role):
    return {"schema": "ddp72-progress-v1", "role": role, "status": "running", "current": "setup",
            "actual": {name: {"attempted": 0, "completed": 0} for name in METRICS},
            "cases": {}, "events": [], "environment": None, "failure": None}


def boundary(state, save, metric, label, function, capture=None):
    state["current"] = label
    event = {"metric": metric, "label": label, "status": "attempted"}
    state["events"].append(event)
    state["actual"][metric]["attempted"] += 1
    save()
    result = function()
    state["actual"][metric]["completed"] += 1
    event["status"] = "returned"
    if capture is not None:
        capture(result)  # Copies to ordinary numbers; failures still retain completed count.
    save()
    return result


def load_runtime(cfg):
    # This is deliberately below the pure-JSON verification path.
    import torch
    require(sys.version_info[:2] == (3, 12), "use Python 3.12")
    require(str(torch.__version__) == cfg["implementation"]["torch_build"], "use fixed Torch 2.8.0+cpu")
    require(torch.version.cuda is None, "CPU build required")
    require(torch.distributed.is_available() and torch.distributed.is_gloo_available(),
            "this build has no distributed/Gloo support")
    torch.set_num_threads(cfg["implementation"]["torch_intraop_threads"])
    torch.set_num_interop_threads(cfg["implementation"]["torch_interop_threads"])
    spec = importlib.util.spec_from_file_location("ddp72_model", HERE / "model.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    env = {"python": sys.version, "torch": str(torch.__version__), "cuda": torch.version.cuda,
           "os": platform.platform(), "cpu": platform.processor(), "gloo_compiled": True,
           "threads": torch.get_num_threads(), "interop_threads": torch.get_num_interop_threads()}
    return torch, module, env


def rng_identity(torch):
    # Reading the generator state does not draw a model/data sample.
    return hashlib.sha256(bytes(torch.get_rng_state().tolist())).hexdigest()


def make_model(torch, module, cfg, case, state, save, offset):
    case["model_rng_before"] = rng_identity(torch)
    model = boundary(state, save, "model_construction", case["id"] + ":model",
                     lambda: module.Bigram(offset),
                     lambda m: case.update(initial_before_ddp=module.snapshot(m)))
    case["model_rng_after"] = rng_identity(torch)
    require(case["model_rng_before"] == case["model_rng_after"], "model construction consumed RNG")
    require(not list(model.buffers()), "model unexpectedly has buffers")
    require([name for name, _ in model.named_parameters()] ==
            [p["name"] for p in cfg["model"]["parameters_in_order"]], "parameter registration order")
    save()
    return model


def token_losses(module, logits, targets, mask, record, state, save):
    positions = targets.numel()
    valid = int(mask.sum().item())
    state["current"] = record["label"] + ":cross_entropy"
    for metric, amount in (("ce_positions", positions), ("valid_targets", valid)):
        state["actual"][metric]["attempted"] += amount
    save()
    ce = module.token_cross_entropy(logits, targets)
    for metric, amount in (("ce_positions", positions), ("valid_targets", valid)):
        state["actual"][metric]["completed"] += amount
    record["ce"] = module.tensor_numbers(ce)
    record["mask"] = module.tensor_numbers(mask)
    record["physical_positions"] = positions
    record["valid_targets"] = valid
    save()
    return ce


def record_loss(module, loss_sum, loss, record, save):
    # Only evidence capture is shared; each path below writes its own reduction.
    record["loss_sum"] = module.tensor_numbers(loss_sum)
    record["backward_loss"] = module.tensor_numbers(loss)
    record["requires_grad"] = bool(loss.requires_grad)
    require(loss.requires_grad, "masked loss became disconnected")
    save()


def optimizer_snapshot(optimizer):
    result = optimizer.state_dict()
    require(result["state"] == {}, "plain SGD should have no momentum state")
    return result


def run_reference(torch, module, cfg, definition, state, save, directory):
    case = {"id": definition["id"], "status": "running", "microbatches": []}
    state["cases"][case["id"]] = case
    save()
    model = make_model(torch, module, cfg, case, state, save, offset=0.0)
    optimizer = torch.optim.SGD(model.parameters(), **{k: cfg["optimizer"][k]
                                                     for k in ("lr", "momentum", "weight_decay")})
    optimizer.zero_grad(set_to_none=True)
    case["zero_grad_calls"] = 1
    rows = cfg["rows_in_full_batch_order"]
    x = torch.tensor([row["x"] for row in rows], dtype=torch.long)
    y = torch.tensor([row["y"] for row in rows], dtype=torch.long)
    mask = torch.tensor(definition["masks_in_full_batch_order"], dtype=torch.float64)
    # The reference counts the full mask directly, without candidate scaling or communication.
    n = sum(sum(row) for row in definition["masks_in_full_batch_order"])
    require(n > 0, "the two fixed reference cases must have valid targets")
    case["global_targets"] = n
    record = {"label": case["id"] + ":full_batch", "row_indices": [0, 1, 2, 3], "no_sync": False}
    case["microbatches"].append(record)
    logits = boundary(state, save, "forward", record["label"] + ":forward", lambda: model(x),
                      lambda value: record.update(logits=module.tensor_numbers(value)))
    ce = token_losses(module, logits, y, mask, record, state, save)
    loss_sum = (ce * mask).sum()
    loss = loss_sum / n
    record_loss(module, loss_sum, loss, record, save)
    boundary(state, save, "backward", record["label"] + ":backward", loss.backward,
             lambda _: case.update(gradients=module.snapshot(model, gradients=True)))
    boundary(state, save, "optimizer_step", case["id"] + ":step", optimizer.step,
             lambda _: case.update(updated_parameters=module.snapshot(model),
                                   optimizer=optimizer_snapshot(optimizer)))
    case["checkpoint"] = {"case_id": case["id"], "completed_updates": 1, "consumed_rows": 4,
                          "world_size_reference": 1, "global_targets": n, "resume_executed": False}
    case["status"] = "complete"
    save()
    write_json(directory / f"reference-{case['id']}.json", case, exclusive=True)


def run_rank_case(torch, module, cfg, definition, rank, state, save, directory):
    case = {"id": definition["id"], "status": "running", "rank": rank, "microbatches": []}
    state["cases"][case["id"]] = case
    save()
    offset = cfg["model"]["rank1_pre_ddp_offset"] if rank == 1 else 0.0
    model = make_model(torch, module, cfg, case, state, save, offset)
    options = cfg["ddp"]
    ddp = boundary(state, save, "ddp_construction", case["id"] + ":DDP",
                   lambda: torch.nn.parallel.DistributedDataParallel(
                       model, device_ids=None, output_device=None, init_sync=True,
                       broadcast_buffers=False, find_unused_parameters=False,
                       static_graph=False, gradient_as_bucket_view=False,
                       bucket_cap_mb=options["bucket_cap_mib"]),
                   lambda wrapped: case.update(initial_after_ddp=module.snapshot(wrapped.module)))
    row_indices = [i for i, row in enumerate(cfg["rows_in_full_batch_order"]) if row["rank"] == rank]
    local_count = sum(sum(definition["masks_in_full_batch_order"][i]) for i in row_indices)
    count = torch.tensor(local_count, dtype=torch.int64, device="cpu")
    case["local_targets"] = local_count
    boundary(state, save, "denominator_allreduce", case["id"] + ":count_SUM",
             lambda: torch.distributed.all_reduce(count, op=torch.distributed.ReduceOp.SUM),
             lambda _: case.update(global_targets=int(count.item())))
    n = case["global_targets"]
    if n == 0:  # Contract only: neither fixed case enters this branch.
        case["status"] = "skipped_global_zero"
        save()
        return
    require(n == definition["global_valid_targets"], "unexpected global denominator")
    optimizer = torch.optim.SGD(ddp.parameters(), **{k: cfg["optimizer"][k]
                                                   for k in ("lr", "momentum", "weight_decay")})
    optimizer.zero_grad(set_to_none=True)
    case["zero_grad_calls"] = 1
    for microbatch, row_index in enumerate(row_indices):
        row = cfg["rows_in_full_batch_order"][row_index]
        x = torch.tensor([row["x"]], dtype=torch.long)
        y = torch.tensor([row["y"]], dtype=torch.long)
        mask = torch.tensor([definition["masks_in_full_batch_order"][row_index]], dtype=torch.float64)
        record = {"label": f"{case['id']}:micro{microbatch}", "row_indices": [row_index],
                  "no_sync": microbatch == 0}
        case["microbatches"].append(record)
        # The forward is inside no_sync too; the final backward synchronises the accumulated window.
        with ddp.no_sync() if microbatch == 0 else nullcontext():
            logits = boundary(state, save, "forward", record["label"] + ":forward", lambda: ddp(x),
                              lambda value: record.update(logits=module.tensor_numbers(value)))
            ce = token_losses(module, logits, y, mask, record, state, save)
            loss_sum = (ce * mask).sum()
            loss = cfg["world_size"] * loss_sum / n
            record_loss(module, loss_sum, loss, record, save)
            boundary(state, save, "backward", record["label"] + ":backward", loss.backward,
                     lambda _: record.update(gradients_after_backward=module.snapshot(model, gradients=True)))
    case["gradients"] = module.snapshot(model, gradients=True)
    save()
    boundary(state, save, "optimizer_step", case["id"] + ":step", optimizer.step,
             lambda _: case.update(updated_parameters=module.snapshot(model),
                                   optimizer=optimizer_snapshot(optimizer)))
    case["checkpoint"] = {"case_id": case["id"], "completed_updates": 1, "consumed_microbatches": 2,
                          "world_size": 2, "global_targets": n, "resume_executed": False}
    case["status"] = "complete"
    save()
    write_json(directory / f"rank-{rank}-{case['id']}.json", case, exclusive=True)


def worker(rank, directory_string, uri):
    directory = Path(directory_string)
    cfg = config()
    state = new_progress(f"rank-{rank}")
    state["rank"], state["rendezvous_uri"] = rank, uri
    save = lambda: write_json(directory / f"rank-{rank}-progress.json", state)
    save()
    torch = None
    try:
        require(read_json(directory / "sources.json") == source_manifest(), "worker source identity")
        torch, module, env = load_runtime(cfg)
        state["environment"] = env
        boundary(state, save, "group_init", "init_process_group",
                 lambda: torch.distributed.init_process_group(
                     backend="gloo", init_method=uri, rank=rank, world_size=2,
                     timeout=timedelta(seconds=cfg["runtime_limits"]["process_group_timeout_seconds"])))
        require(torch.distributed.get_rank() == rank and torch.distributed.get_world_size() == 2,
                "rank/world identity")
        for definition in cfg["cases"]:
            run_rank_case(torch, module, cfg, definition, rank, state, save, directory)
        state["status"], state["current"] = "complete", "complete"
        save()
    except BaseException as error:
        state["status"], state["failure"] = "failed", failure(error)
        save()
        raise
    finally:
        state["group_cleanup"] = "not_initialized"
        if torch is not None and torch.distributed.is_initialized():
            state["group_cleanup"] = "attempted"
            save()
            try:
                torch.distributed.destroy_process_group()
                state["group_cleanup"] = "complete"
            except BaseException as error:
                state["group_cleanup"] = "failed"
                state["status"], state["failure"] = "failed", failure(error)
                save()
                raise
        save()


def near(candidate, reference, cfg, label):
    finite_tree(candidate)
    finite_tree(reference)
    tolerance = cfg["comparison"]
    require(abs(candidate - reference) <= tolerance["atol"] + tolerance["rtol"] * abs(reference), label)


def flat_snapshot(snapshot, cfg):
    require(set(snapshot) == {p["name"] for p in cfg["model"]["parameters_in_order"]}, "parameter identities")
    values = []
    for parameter in cfg["model"]["parameters_in_order"]:
        item = snapshot[parameter["name"]]
        require(item["shape"] == parameter["shape"] and item["dtype"] == "float64"
                and item["device"] == "cpu", "parameter shape/dtype/device")
        count = math.prod(parameter["shape"])
        require(len(item["values"]) == count and all(type(x) in (int, float) for x in item["values"]),
                "parameter value count/type")
        finite_tree(item)
        values.extend(item["values"])
    require(len(values) == 54, "54 parameters required")
    return values


def check_role_values(cfg, state, directory):
    role = state["role"]
    require(state["schema"] == "ddp72-progress-v1" and state["status"] == "complete", f"{role} incomplete")
    require(set(state["cases"]) == {c["id"] for c in cfg["cases"]}, "case identities")
    env = state["environment"]
    require(env["torch"] == cfg["implementation"]["torch_build"] and env["cuda"] is None
            and env["python"].startswith("3.12.")
            and env["gloo_compiled"] is True and env["threads"] == 1 and env["interop_threads"] == 1,
            "runtime environment")
    expected_initial = [(j % 7 - 3) / 16 for j in range(54)]
    rank = None if role == "reference" else int(role[-1])
    if rank is not None:
        require(state["rank"] == rank, "progress rank identity")
    for definition in cfg["cases"]:
        case = state["cases"][definition["id"]]
        require(case == read_json(directory / f"{role}-{definition['id']}.json"), "case/progress identity")
        require(case["status"] == "complete" and case["global_targets"] == definition["global_valid_targets"],
                "completed case/denominator")
        require(case["model_rng_before"] == case["model_rng_after"], "literal model RNG")
        before = flat_snapshot(case["initial_before_ddp"], cfg)
        offset = 0.125 if rank == 1 else 0.0
        require(before == [value + offset for value in expected_initial], "initial weights")
        if rank is not None:
            require(flat_snapshot(case["initial_after_ddp"], cfg) == expected_initial, "DDP initial sync")
            require(case["rank"] == rank and case["local_targets"] == definition["rank_valid_targets"][rank],
                    "rank-local denominator")
        require(case["zero_grad_calls"] == 1, "one zero_grad per window")
        expected_rows = [[0, 1, 2, 3]] if rank is None else [[rank * 2], [rank * 2 + 1]]
        require(len(case["microbatches"]) == len(expected_rows), "microbatch count")
        for index, (record, row_indices) in enumerate(zip(case["microbatches"], expected_rows)):
            masks = [definition["masks_in_full_batch_order"][i] for i in row_indices]
            require(record["row_indices"] == row_indices and record["mask"] == masks, "mask/row identity")
            require(record["no_sync"] is (rank is not None and index == 0), "no_sync placement")
            require(record["requires_grad"] is True, "graph-connected loss")
            require(len(record["ce"]) == len(row_indices) and all(len(row) == 3 for row in record["ce"]),
                    "CE shape")
            require(len(record["logits"]) == len(row_indices)
                    and all(len(row) == 3 and all(len(v) == 6 for v in row) for row in record["logits"]),
                    "logits shape")
            finite_tree(record)
            total = sum(value * mask for ce_row, mask_row in zip(record["ce"], masks)
                        for value, mask in zip(ce_row, mask_row))
            valid = sum(sum(row) for row in masks)
            require(record["physical_positions"] == 3 * len(row_indices) and record["valid_targets"] == valid,
                    "CE/target presentations")
            near(record["loss_sum"], total, cfg, "saved masked loss")
            multiplier = 1 if rank is None else 2
            near(record["backward_loss"], multiplier * total / definition["global_valid_targets"], cfg,
                 "saved backward scaling")
            if rank is not None:
                accumulated = flat_snapshot(record["gradients_after_backward"], cfg)
                if rank == 1 and index == 0:
                    require(all(value == 0 for value in accumulated), "empty no_sync microbatch local gradient")
        gradients = flat_snapshot(case["gradients"], cfg)
        if rank is not None:
            require(case["gradients"] == case["microbatches"][-1]["gradients_after_backward"],
                    "final synchronized gradient snapshot")
        updated = flat_snapshot(case["updated_parameters"], cfg)
        for j, (weight, grad, update) in enumerate(zip(expected_initial, gradients, updated)):
            near(update, weight - cfg["optimizer"]["lr"] * grad, cfg, f"SGD coordinate {j}")
        optimizer = case["optimizer"]
        require(optimizer["state"] == {} and len(optimizer["param_groups"]) == 1, "SGD state")
        group = optimizer["param_groups"][0]
        require(group["params"] == [0, 1, 2], "optimizer parameter identity")
        for key in ("lr", "momentum", "weight_decay"):
            require(group[key] == cfg["optimizer"][key], f"optimizer {key}")
        expected_checkpoint = {"case_id": definition["id"], "completed_updates": 1,
                               "global_targets": definition["global_valid_targets"], "resume_executed": False}
        expected_checkpoint.update({"consumed_rows": 4, "world_size_reference": 1} if rank is None
                                   else {"consumed_microbatches": 2, "world_size": 2})
        require(case["checkpoint"] == expected_checkpoint, "completed checkpoint boundary")
    expected = {name: 0 for name in METRICS}
    expected.update(forward=2 if rank is None else 4, backward=2 if rank is None else 4,
                    optimizer_step=2, model_construction=2, ce_positions=24 if rank is None else 12,
                    valid_targets=11 if rank is None else (10 if rank == 0 else 1),
                    ddp_construction=0 if rank is None else 2,
                    denominator_allreduce=0 if rank is None else 2, group_init=0 if rank is None else 1)
    require(set(state["actual"]) == set(METRICS), "counter identities")
    for name, count in expected.items():
        require(state["actual"][name] == {"attempted": count, "completed": count}, f"{role} budget {name}")
        if name not in ("ce_positions", "valid_targets"):
            events = [e for e in state["events"] if e["metric"] == name]
            require(len(events) == count and all(e["status"] == "returned" for e in events), "boundary events")


def inspect_saved_values(directory, cfg):
    roles = {name: read_json(directory / f"{name}-progress.json") for name in ("reference", "rank-0", "rank-1")}
    for name, state in roles.items():
        require(state["role"] == name, "role identity")
        finite_tree(state)
        check_role_values(cfg, state, directory)
        if name != "reference":
            require(state["group_cleanup"] == "complete", "worker group cleanup")
    comparisons = []
    for definition in cfg["cases"]:
        key = definition["id"]
        reference = roles["reference"]["cases"][key]
        for role in ("rank-0", "rank-1"):
            for field in ("gradients", "updated_parameters"):
                actual = flat_snapshot(roles[role]["cases"][key][field], cfg)
                target = flat_snapshot(reference[field], cfg)
                for j, (a, b) in enumerate(zip(actual, target)):
                    near(a, b, cfg, f"{key}/{role}/{field}/{j}")
                comparisons.append({"case": key, "role": role, "field": field, "coordinates": 54,
                                    "max_absolute_error": max(abs(a - b) for a, b in zip(actual, target))})
    totals = {name: sum(s["actual"][name]["completed"] for s in roles.values()) for name in METRICS}
    require(totals["forward"] == totals["backward"] == 10 and totals["optimizer_step"] == 6,
            "total F/B/step budget")
    require(totals["valid_targets"] == 22 and totals["ce_positions"] == 48, "total target budget")
    return {"comparisons": comparisons, "actual_completed": totals,
            "numerical_replay": False, "new_model_calls": 0, "new_communication_calls": 0}


def expected_files(cfg):
    names = ["config.json", "sources.json", "run.json"]
    for role in ("reference", "rank-0", "rank-1"):
        names.append(f"{role}-progress.json")
        names.extend(f"{role}-{case['id']}.json" for case in cfg["cases"])
    return names


def verify_generation_sources(saved):
    expected = source_manifest()
    # The published Linux result predates the portable read-only verifier.
    # Rebind only that exact driver to its archived bytes; all other inputs
    # and the complete contract manifest must still match.
    name = "labs/72-data-parallel-training/run_lab.py"
    legacy_sha = "26e852cdec28a8ed4124e79f58cbfac1c4a1697783eecf22e3982aab564ee582"
    drivers = [row for row in saved["sources"] if row["path"] == name]
    if len(drivers) == 1 and drivers[0]["sha256"] == legacy_sha:
        archived = identity(HERE / "archived-source/reference-v1/run_lab.py", name)
        require(archived["sha256"] == legacy_sha, "original driver identity")
        expected["sources"] = [archived if row["path"] == name else row for row in expected["sources"]]
    require(saved == expected, "source/contract identity")


def verify_saved(directory):
    directory = directory.resolve()
    cfg = config()
    manifest = read_json(directory / "artifacts.json")
    require(manifest["schema"] == "ddp72-artifacts-v1" and set(manifest["files"]) == set(expected_files(cfg)),
            "artifact names/schema")
    for name, saved in manifest["files"].items():
        require(saved == identity(directory / name, name), f"artifact identity {name}")
    require((directory / "config.json").read_bytes() == (HERE / "config.json").read_bytes(), "saved config")
    verify_generation_sources(read_json(directory / "sources.json"))
    run = read_json(directory / "run.json")
    require(run["schema"] == "ddp72-run-v1" and run["status"] == "complete", "run incomplete")
    require(run["config_sha256"] == CONFIG_SHA and run["sources_sha256"] == sha(directory / "sources.json"),
            "run source binding")
    require(run["planned"] == cfg["budget"], "planned budget identity")
    require(run["workers_started"] == run["workers_start_attempted"] == 2
            and len(run["workers"]) == 2 and run["timed_out"] is False,
            "worker lifecycle")
    require([p["rank"] for p in run["workers"]] == [0, 1]
            and all(p["exitcode"] == 0 and p["alive"] is False for p in run["workers"]), "worker exits")
    require(run["temporary_cleanup"]["status"] == "complete", "temporary cleanup")
    rendezvous = run["rendezvous"]
    platform_name = read_json(directory / "reference-progress.json")["environment"]["os"]
    flavor = PureWindowsPath if platform_name.startswith("Windows") else PurePosixPath
    recorded_store = flavor(rendezvous["store"])
    require(rendezvous["method"] == "file" and rendezvous["tcpstore_used"] is False
            and rendezvous["store_absent_before_init"] is True
            and recorded_store.is_absolute() and rendezvous["uri"] == recorded_store.as_uri(), "FileStore identity")
    require(run["temporary_cleanup"]["directory"] == rendezvous["directory"]
            and run["temporary_cleanup"]["store"] == rendezvous["store"], "cleanup identity")
    require(run["worker_deadline_policy"] == {"seconds": 120, "shared_by_workers": True,
            "starts_after_references": True, "cleanup_grace_seconds_per_phase": 5}, "deadline identity")
    for rank in (0, 1):
        require(read_json(directory / f"rank-{rank}-progress.json")["rendezvous_uri"] == rendezvous["uri"],
                "worker rendezvous identity")
    summary = inspect_saved_values(directory, cfg)
    require(summary == run["validation"], "saved validation does not match saved arrays")
    return {"status": "verified", "new_model_calls": 0, "new_communication_calls": 0,
            "report_sha256": sha(directory / "run.json")}


def prepare_rendezvous(run):
    base = Path(tempfile.gettempdir()).resolve()
    require(str(base).isascii(), "FileStore requires an ASCII temporary base for this fixed example")
    if os.name == "nt":
        require(base.drive.endswith(":"), "this fixed Windows example uses a local-drive FileStore")
    directory = Path(tempfile.mkdtemp(prefix="llm-ddp72-", dir=base)).resolve()
    store = directory / "store"
    run["rendezvous"] = {"method": "file", "base": str(base), "directory": str(directory),
                          "store": str(store), "uri": None, "store_absent_before_init": None,
                          "tcpstore_used": False}
    require(directory.parent == base and str(directory).isascii() and not store.exists(), "temporary path")
    uri = store.as_uri()  # Windows local drive: file:///C:/.../store, as the fixed docs specify.
    if os.name == "nt":
        require(directory.drive.endswith(":") and uri.startswith("file:///"), "Windows local FileStore URI")
    run["rendezvous"] = {"method": "file", "base": str(base), "directory": str(directory),
                          "store": str(store), "uri": uri, "store_absent_before_init": True,
                          "tcpstore_used": False}
    return uri


def cleanup_temporary(run, safe):
    info = run.get("rendezvous")
    if info is None:
        return {"status": "not_created"}
    if not safe:
        return {"status": "preserved_workers_alive", "directory": info["directory"]}
    original_directory = Path(info["directory"])
    require(not original_directory.is_symlink(), "refuse symlink cleanup")
    directory, base = original_directory.resolve(), Path(info["base"]).resolve()
    store = Path(info["store"])
    require(directory == original_directory and directory.parent == base and directory.name.startswith("llm-ddp72-")
            and store.parent.resolve() == directory and store.name == "store", "unsafe cleanup path")
    require(not directory.is_symlink() and not store.is_symlink(), "refuse symlink cleanup")
    if store.exists():
        require(store.is_file(), "FileStore path is not a file")
        store.unlink()
    # No recursive delete: unexpected files are retained and produce an ordinary failure.
    require(not list(directory.iterdir()), "unexpected files in this run's temporary directory")
    directory.rmdir()
    return {"status": "complete", "directory": str(directory), "store": str(store)}


def reap_own_workers(processes, run, grace):
    actions = []
    for rank, process in processes:
        if process.pid is not None and process.is_alive():
            process.terminate()
            actions.append({"rank": rank, "action": "terminate"})
    deadline = time.monotonic() + grace
    for rank, process in processes:
        if process.pid is not None:
            process.join(max(0.0, deadline - time.monotonic()))
    for rank, process in processes:
        if process.pid is not None and process.is_alive():
            process.kill()
            actions.append({"rank": rank, "action": "kill"})
    kill_deadline = time.monotonic() + grace
    for rank, process in processes:
        if process.pid is not None:
            process.join(max(0.0, kill_deadline - time.monotonic()))
    run["cleanup_actions"] = actions
    run["workers"] = [{"rank": rank, "pid": p.pid, "exitcode": p.exitcode,
                       "alive": p.is_alive() if p.pid is not None else False} for rank, p in processes]


def execute(directory):
    cfg, sources = config(), source_manifest()
    directory.mkdir(parents=True, exist_ok=False)
    (directory / "config.json").write_bytes((HERE / "config.json").read_bytes())
    write_json(directory / "sources.json", sources)
    run = {"schema": "ddp72-run-v1", "status": "running", "current": "setup",
           "config_sha256": CONFIG_SHA, "sources_sha256": sha(directory / "sources.json"),
           "planned": cfg["budget"], "workers_started": 0, "workers_start_attempted": 0,
           "workers": [], "timed_out": False, "rendezvous": None, "failure": None,
           "temporary_cleanup": {"status": "not_created"}, "validation": None}
    save_run = lambda: write_json(directory / "run.json", run)
    reference = new_progress("reference")
    save_reference = lambda: write_json(directory / "reference-progress.json", reference)
    save_run()
    save_reference()
    processes = []
    try:
        uri = prepare_rendezvous(run)
        save_run()
        torch, module, env = load_runtime(cfg)
        reference["environment"] = env
        for definition in cfg["cases"]:
            run["current"] = "reference:" + definition["id"]
            save_run()
            run_reference(torch, module, cfg, definition, reference, save_reference, directory)
        reference["status"], reference["current"] = "complete", "complete"
        save_reference()

        context = mp.get_context("spawn")
        deadline = time.monotonic() + cfg["runtime_limits"]["parent_timeout_seconds"]
        run["worker_deadline_policy"] = {"seconds": 120, "shared_by_workers": True,
                                          "starts_after_references": True, "cleanup_grace_seconds_per_phase": 5}
        for rank in range(2):
            require(time.monotonic() < deadline, "deadline reached before worker launch")
            process = context.Process(target=worker, args=(rank, str(directory), uri), name=f"ddp72-rank-{rank}")
            processes.append((rank, process))
            run["current"] = f"spawn:{rank}"
            run["workers_start_attempted"] += 1
            save_run()
            process.start()
            run["workers_started"] += 1
            run["workers"].append({"rank": rank, "pid": process.pid, "exitcode": None, "alive": True})
            save_run()
        run["current"] = "wait_workers"
        save_run()
        for _, process in processes:
            process.join(max(0.0, deadline - time.monotonic()))
        run["timed_out"] = any(process.is_alive() for _, process in processes)
        require(not run["timed_out"], "shared 120-second worker deadline exceeded")
        require(all(process.exitcode == 0 for _, process in processes), "one or more workers failed")
        run["current"] = "validate_saved_arrays"
        save_run()
        run["validation"] = inspect_saved_values(directory, cfg)
        require(sources == source_manifest(), "source changed during run")
        run["status"], run["current"] = "complete", "complete"
    except BaseException as error:
        run["status"], run["failure"] = "failed", failure(error)
        if reference["status"] != "complete":
            reference["status"], reference["failure"] = "failed", failure(error)
            save_reference()
    finally:
        # Only handles created by this parent, never a system-wide process/port scan.
        cleanup_safe = False
        try:
            reap_own_workers(processes, run, cfg["implementation"]["cleanup_grace_seconds"])
            cleanup_safe = not any(x["alive"] for x in run["workers"])
        except BaseException as error:
            run["worker_cleanup_failure"] = failure(error)
            run["status"] = "failed"
            if run["failure"] is None:
                run["failure"] = failure(error)
        try:
            run["temporary_cleanup"] = cleanup_temporary(run, cleanup_safe)
            require(run["temporary_cleanup"]["status"] in ("complete", "not_created"), "cleanup incomplete")
        except BaseException as error:
            run["temporary_cleanup"] = {"status": "failed", "error": failure(error)}
            run["status"] = "failed"
            if run["failure"] is None:
                run["failure"] = failure(error)
        save_run()
    if run["status"] != "complete":
        raise RuntimeError(f"fixed run failed; completed work remains in {directory}")
    try:
        write_json(directory / "artifacts.json", {"schema": "ddp72-artifacts-v1",
                   "files": {name: identity(directory / name, name) for name in expected_files(cfg)}})
    except BaseException as error:
        run["status"], run["current"] = "failed", "write_artifacts"
        run["failure"] = failure(error)
        save_run()
        raise
    return {"status": "complete", "output": str(directory), "forward": 10, "backward": 10, "step": 6}


def main():
    if not __debug__:
        raise SystemExit("Run without -O; optimized-mode execution is not supported.")
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--output", type=Path)
    choice.add_argument("--verify", type=Path)
    args = parser.parse_args()
    result = verify_saved(args.verify) if args.verify is not None else execute(args.output.resolve())
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
