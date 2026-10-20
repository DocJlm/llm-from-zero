"""Retain process logs and test the public engine with a bounded random-model fixture."""
from pathlib import Path
import argparse
import copy
import json
import shutil
import subprocess
import sys
import time
import torch
from transformers import Qwen3ForCausalLM
from task_v1 import require
from public_io_v1 import COMMON_SOURCES, digest_file, identity, write_json, contracts, current_sources_match
from public_engine_v1 import read_checkpoint, validate_state, restore_state, Runtime, load_weights
from public_steps_v1 import GlobalOrder
from public_model_v1 import optimizer_for
from public_select_v1 import choose, bind_choices, validate_selection
from run_public_fixture_v1 import tiny, build, fixtures

HERE = Path(__file__).resolve().parent


def equal(a, b):
    if isinstance(a, torch.Tensor):
        return isinstance(b, torch.Tensor) and a.dtype == b.dtype and a.shape == b.shape and torch.equal(a, b)
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(equal(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return type(a) is type(b) and len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    return a == b


def state(folder, step):
    path = folder/f"step-{step:03}.pt"
    return read_checkpoint(path, digest_file(path))[0]


def refused(action):
    try:
        action()
    except (ValueError, KeyError, FileNotFoundError, IndexError, RuntimeError) as error:
        return str(error)
    raise AssertionError("invalid input accepted")


def command(output, name, arguments, expected=0):
    argv = [sys.executable, "-X", "utf8", *map(str, arguments)]
    started = time.perf_counter()
    with (output/(name+".stdout")).open("xb") as out, (output/(name+".stderr")).open("xb") as err:
        process = subprocess.run(argv, cwd=HERE.parents[1], stdout=out, stderr=err, timeout=180)
    record = {"argv": argv, "returncode": process.returncode, "expected": expected,
              "seconds": time.perf_counter()-started}
    write_json(output/(name+".command.json"), record)
    require(process.returncode == expected, f"{name} exit {process.returncode}, see retained stderr")
    return record


def synthetic_grid():
    plan, _ = contracts()
    reports = []
    for method in ["full", "lora"]:
        for lr in plan[method+"_lrs"]:
            for seed in plan["seeds"]:
                validations = []
                for step in [0, 50, 100, 150]:
                    new, content, old = .2, 4., .8
                    if method == "full" and step:
                        if lr == plan["full_lrs"][0] and step in [50, 100]:
                            new, content = [.5, .6, .7][plan["seeds"].index(seed)], 3.
                        if lr == plan["full_lrs"][1]:
                            new, content, old = .99, 1., .6
                    validations.append({"step": step, "roles": {
                        "new-validation": {"macro_accuracy": new, "content_mean_nll": content,
                            "unnecessary_refusal_rate": 0., "unsupported_answer_rate": 0.},
                        "old-validation": {"by_category": {"lookup": {"accuracy": old}, "copy": {"accuracy": old}}}}})
                trial = {"method": method, "seed": seed, "learning_rate": lr,
                         "cohort": {"purpose": "synthetic-selection-test-only"}}
                reports.append({"status": "complete", "step": 150, "identity": trial,
                    "validation": validations, "checkpoints": [{"step": n,
                        "sha256": f"synthetic-{method}-{lr}-{seed}-{n}"} for n in [0, 50, 100, 150]]})
    return reports, plan


def audit(output):
    results, guard_results = {}, {}
    final_states = {}
    for method in ["full", "lora"]:
        continuous = state(output/(method+"-continuous"), 3)
        resumed = state(output/(method+"-resumed"), 3)
        prefix = state(output/(method+"-prefix"), 1)
        for key in ["weights", "optimizer", "trainable_names", "trainable_spec", "order", "rank_rng",
                    "history", "sample_presentations", "target_presentations", "identity"]:
            require(equal(continuous[key], resumed[key]), method+" recovery "+key)
        for before, after in zip(continuous["validation"], resumed["validation"]):
            require(equal({k: v for k, v in before.items() if k != "report"},
                          {k: v for k, v in after.items() if k != "report"}), "validation logical equality")
        a, b = GlobalOrder(32, 17081), GlobalOrder(32, 17081)
        a.restore(continuous["order"]); b.restore(resumed["order"])
        require(a.next() == b.next(), "next batch after recovery")
        initial = state(output/(method+"-continuous"), 0)
        model = build(method)
        optimizer = optimizer_for(model, initial["identity"]["learning_rate"], initial["identity"]["optimizer"])
        restore_state(initial, initial["identity"], model, optimizer, GlobalOrder(32, 17081), Runtime())
        require(model.lm_head.weight is model.model.embed_tokens.weight, "shared head after step0 restore")
        restore_state(prefix, prefix["identity"], model, optimizer, GlobalOrder(32, 17081), Runtime())
        input_before = copy.deepcopy(prefix)
        next(iter(optimizer.state.values()))["exp_avg"].add_(1)
        require(equal(prefix, input_before), "restored optimizer aliases input checkpoint")
        require("lm_head.weight" not in continuous["weights"]["tensors"], "duplicate tied head saved")
        if method == "lora":
            require(all(k.endswith((".lora_A", ".lora_B")) for k in continuous["weights"]["tensors"]), "adapter-only checkpoint")
            require(sum(p.numel() for p in continuous["weights"]["tensors"].values()) == 8192, "all adapter values")
        final_states[method] = continuous
        results[method+"_complete_recovery"] = {"equal_fields": 11, "equal_validation_points": 4,
            "next_batch_equal": True, "checkpoint_input_not_mutated": True,
            "excluded_from_equality": ["artifact paths and their hashes", "elapsed time", "resume ancestry"]}
    # Negative mutations change one invariant each; they are never used for training.
    source = final_states["full"]
    mutations = {
        "missing_rank": lambda s: s["rank_rng"].clear(),
        "world_size": lambda s: s["identity"]["cohort"].update(world_size=2),
        "learning_rate": lambda s: s["identity"].update(learning_rate=9.),
        "missing_moment": lambda s: s["optimizer"]["state"].pop(0),
        "moment_shape": lambda s: s["optimizer"]["state"][0].update(exp_avg=torch.zeros(1)),
        "order_digest": lambda s: s["rank_rng"][0].update(order_digest="wrong"),
        "history_counter": lambda s: s.update(sample_presentations=0),
        "validation_timeline": lambda s: s["validation"].pop(),
    }
    for name, change in mutations.items():
        bad = copy.deepcopy(source); change(bad)
        guard_results[name] = refused(lambda: validate_state(bad, bad["identity"]))
    path = output/"full-continuous/step-003.pt"
    guard_results["external_sha"] = refused(lambda: read_checkpoint(path, "0"*64))
    guard_results["partial_suffix"] = refused(lambda: read_checkpoint(str(path)+".part", digest_file(path)))
    lonely = output/"unmarked.pt"
    shutil.copyfile(path, lonely)
    guard_results["missing_marker"] = refused(lambda: read_checkpoint(lonely, digest_file(lonely)))
    guard_results["fixture_as_public"] = refused(lambda: current_sources_match(source["identity"]["cohort"]))
    bad_weights = copy.deepcopy(source["weights"])
    bad_weights["tensors"].pop(next(iter(bad_weights["tensors"])))
    guard_results["missing_weight"] = refused(lambda: load_weights(build("full"), bad_weights, "full", 3))
    # Exercise the actual local serialization API, without any pretrained model or network.
    model = tiny().eval()
    local = output/"tiny-local-model"
    model.save_pretrained(local, safe_serialization=True)
    loaded = Qwen3ForCausalLM.from_pretrained(str(local), local_files_only=True,
        trust_remote_code=False, dtype=torch.float32, attn_implementation="eager", device_map=None).eval()
    x = torch.tensor([[67, 49, 58]])
    with torch.no_grad():
        require(torch.equal(model(x).logits, loaded(x).logits), "local save/load logits")
    require(loaded.lm_head.weight is loaded.model.embed_tokens.weight, "local load tied weights")
    results["local_pretrained_API"] = {"tiny_random_model_only": True, "logits_bitwise_equal": True,
                                       "fixed_public_pretrained_weights_loaded": False}
    reports, plan = synthetic_grid()
    selection = choose(reports, plan)
    require(selection["selected"]["full"]["learning_rate"] == plan["full_lrs"][0]
            and selection["selected"]["full"]["step"] == 50, "guardrails and common step")
    require(selection["selected"]["lora"]["step"] == 0
            and selection["selected"]["lora"]["learning_rate"] == plan["lora_lrs"][0], "tie order")
    baseline, bound = bind_choices(reports, selection, plan)
    require(len(bound["full"]) == len(bound["lora"]) == 3
            and {r["function_key"] for r in bound["lora"]} == {"base"}, "seed retention and step0 dedup")
    synthetic = output/"synthetic-selection"
    synthetic.mkdir()
    artifacts = []
    for i, report in enumerate(reports):
        p = synthetic/f"trial-{i:02}.json"; write_json(p, report); artifacts.append(identity(p))
    selection_file = {"schema": "lab122-public-selection-v1", "cohort": reports[0]["identity"]["cohort"],
        "arithmetic": selection, "baseline": baseline, "selected_checkpoints": bound,
        "all_trial_reports": artifacts, "selector_source_sha256": digest_file(HERE/"public_select_v1.py"),
        "confirmation_results_used": False}
    validate_selection(selection_file)
    write_json(synthetic/"selection.json", selection_file)
    bad = copy.deepcopy(selection_file); bad["selected_checkpoints"]["full"][0]["checkpoint"]["step"] = 150
    guard_results["tampered_selection_binding"] = refused(lambda: validate_selection(bad))
    guard_results["missing_trial"] = refused(lambda: choose(reports[:-1], plan))
    guard_results["duplicate_trial"] = refused(lambda: choose(reports+[reports[0]], plan))
    partial = copy.deepcopy(reports); partial[0]["status"] = "partial"
    guard_results["partial_trial"] = refused(lambda: choose(partial, plan))
    none = copy.deepcopy(reports)
    for report in none:
        for v in report["validation"]:
            v["roles"]["new-validation"]["unnecessary_refusal_rate"] = .2
    require(all(v is None for v in choose(none, plan)["selected"].values()), "no eligible method")
    results["synthetic_selection"] = {"trial_count": 12, "common_step_full": 50,
        "lora_step0_base_only": True, "no_eligible_case_checked": True,
        "synthetic_numbers_are_not_model_measurements": True}
    runs = [json.loads((output/f"{m}-{part}/run.json").read_bytes())
            for m in ["full", "lora"] for part in ["continuous", "prefix", "resumed"]]
    updates = sum(r["actual_optimizer_updates"] for r in runs)
    require(updates == 12, "bounded actual update count")
    evaluations = [json.loads(p.read_bytes()) for p in output.glob("*-*/evaluation-*/report.json")]
    result = {"scope": "random-Qwen CPU process and selection arithmetic checks only",
        "checks": results, "negative_guards": guard_results, "guard_count": len(guard_results),
        "actual_optimizer_updates": updates, "actual_backward_calls": updates*16,
        "actual_sample_presentations": sum(r["actual_sample_presentations"] for r in runs),
        "actual_target_presentations": sum(r["actual_target_presentations"] for r in runs),
        "evaluation_points": len(evaluations), "evaluation_rows": sum(r["attempts"] for r in evaluations),
        "greedy_forward_calls": sum(r["greedy_steps"] for r in evaluations),
        "checkpoint_files": len(list(output.glob("*-*/step-*.pt"))),
        "pretrained_model_execution": False, "CUDA_or_collective": False, "public_optimizer_updates": 0}
    write_json(output/"audit.json", result)
    return result


def run(output):
    output = Path(output).resolve()
    require(not output.exists(), "fixture output already exists")
    output.mkdir(parents=True)
    snapshots = output/"source-before-execution"; snapshots.mkdir()
    sources = COMMON_SOURCES+["run_public_fixture_v1.py", "test_public_pipeline_v1.py", "public-fixture-contract-v1.json"]
    for name in sources:
        shutil.copyfile(HERE/name, snapshots/name)
    write_json(output/"before-execution.json", {"scope": "bounded CPU fixture", "sources":
        {name: digest_file(HERE/name) for name in sources}, "planned_optimizer_updates": 12})
    for method in ["full", "lora"]:
        for part, extra in [("continuous", []), ("prefix", ["--until", "1"]), ("resumed", None)]:
            if extra is None:
                path = output/(method+"-prefix")/"step-001.pt"
                extra = ["--resume", str(path), "--resume-sha", digest_file(path)]
            command(output, method+"-"+part, [HERE/"run_public_fixture_v1.py", "--method", method,
                "--output", output/(method+"-"+part), *extra])
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    result = audit(output)
    command(output, "existing-output-refusal", [HERE/"run_public_fixture_v1.py", "--method", "full",
            "--output", output/"full-continuous"], expected=1)
    for name in ["public_train_v1.py", "public_select_v1.py", "public_confirm_v1.py"]:
        command(output, name+"-help", [HERE/name, "--help"])
    command(output, "public-cpu-refusal", [HERE/"public_train_v1.py", "--method", "full",
        "--seed", "17081", "--learning-rate", "1e-5", "--model-dir", output/"absent-model",
        "--prepared", output/"absent-data", "--prepared-sha", "0"*64, "--output", output/"must-not-exist"], expected=1)
    command(output, "confirmation-cpu-refusal", [HERE/"public_confirm_v1.py", "--selection", output/"absent-selection",
        "--selection-sha", "0"*64, "--model-dir", output/"absent-model", "--prepared", output/"absent-data",
        "--output", output/"must-not-exist-confirm"], expected=1)
    require(not (output/"must-not-exist").exists() and not (output/"must-not-exist-confirm").exists(), "no CPU public fallback")
    require(all(digest_file(HERE/n) == digest_file(snapshots/n) for n in sources), "source changed during checks")
    write_json(output/"closure.json", {"passed": True, "checks": identity(output/"audit.json"),
        "command_records": [identity(p) for p in sorted(output.glob("*.command.json"))],
        "source_unchanged_during_execution": True, "pretrained_weights_downloaded": False})
    print(json.dumps({k: result[k] for k in ["actual_optimizer_updates", "guard_count", "evaluation_rows", "greedy_forward_calls"]}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    run(parser.parse_args().output)
