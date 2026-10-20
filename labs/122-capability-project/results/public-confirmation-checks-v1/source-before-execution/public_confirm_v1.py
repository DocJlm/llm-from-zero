"""Frozen-selection confirmation scoring; no fitting or selection from confirmation data."""
from pathlib import Path
import argparse
import json
import os
import time
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
import torch
from task_v1 import require, paired_retention
from public_protocol_v1 import ByteVocabulary
from public_model_v1 import build_model
from public_io_v1 import (digest_file, identity, write_json, append_json, verify_file, current_sources_match,
                           verify_prepared, read_rows)
from public_engine_v1 import read_checkpoint, load_weights, Runtime
from public_evaluate_v1 import evaluate_sets
from public_select_v1 import validate_selection


def score_candidates(candidates, aliases, datasets, decoder, device, output, selection_sha,
                     load_candidate, maximum=64, eos_id=151645, pad_id=151643, context=1024):
    """Shared scoring/retention loop; the public caller performs the frozen-selection gate first."""
    output = Path(output)
    runtime = Runtime(device=device)
    reports, resources = {}, []
    started = time.perf_counter()
    require("base" in candidates and aliases.get("baseline") == "base"
            and set(aliases.values()) <= set(candidates), "confirmation candidate mapping")
    try:
        for index, (key, entry) in enumerate(candidates.items()):
            tick = time.perf_counter()
            if runtime.device.type == "cuda":
                torch.cuda.reset_peak_memory_stats(runtime.device)
            model = load_candidate(entry)
            model.to(runtime.device)
            runtime.synchronize()
            append_json(output/"events.jsonl", {"phase": "load_and_transfer", "model": key,
                "seconds": time.perf_counter()-tick})
            tick = time.perf_counter()
            reports[key] = evaluate_sets(model, datasets, decoder, runtime.device, output/f"model-{index:02}",
                {"identity": entry["identity"], "step": entry["checkpoint"]["step"], "purpose": "confirmation",
                 "selection_sha256": selection_sha}, maximum=maximum, eos_id=eos_id, pad_id=pad_id, context=context)
            runtime.synchronize()
            resources.append({"model": key, **runtime.resource()})
            append_json(output/"events.jsonl", {"phase": "score", "model": key,
                "seconds": time.perf_counter()-tick, "attempts": reports[key]["attempts"]})
            del model
            if runtime.device.type == "cuda":
                torch.cuda.empty_cache()
        def old_records(key):
            report = json.loads(verify_file(reports[key]["report"]).read_bytes())
            record_file = next(e for e in report["records"] if Path(e["path"]).stem == "old-confirmation")
            return {r["id"]: r for r in [json.loads(line) for line in verify_file(record_file).read_bytes().splitlines()]}
        before = old_records("base")
        retention = {}
        for label, key in aliases.items():
            if label != "baseline":
                after = old_records(key)
                retention[label] = {task: paired_retention(
                    {i: r["score"]["correct"] for i, r in before.items() if r["task"] == task},
                    {i: r["score"]["correct"] for i, r in after.items() if r["task"] == task})
                    for task in ["lookup", "copy"]}
        result = {"schema": "lab122-public-confirmation-v1", "selection_sha256": selection_sha,
            "scored_unique_models": len(candidates), "aliases": aliases, "reports": reports,
            "old_task_retention": retention, "reselection_performed": False, "resources": resources,
            "seconds_including_loading_and_scoring": time.perf_counter()-started,
            "optimizer_updates": 0, "currency_cost": None}
        write_json(output/"report.json", result)
        return result
    except Exception as error:
        write_json(output/"failure.json", {"error": repr(error), "completed_models": list(reports),
            "seconds": time.perf_counter()-started, "reselection_performed": False,
            "optimizer_updates": 0, "resource_at_failure": runtime.resource()})
        raise


def run(args):
    require(torch.cuda.is_available() and torch.cuda.is_bf16_supported(), "BF16 CUDA required for confirmation; no automatic CPU/public-model fallback")
    require(int(os.environ.get("WORLD_SIZE", "1")) == 1, "confirmation uses one process and one GPU")
    torch.cuda.set_device(0)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.use_deterministic_algorithms(True)
    output = Path(args.output)
    require(not output.exists(), "confirmation output already exists")
    selection_path = Path(args.selection)
    require(digest_file(selection_path) == args.selection_sha, "selection external SHA")
    selection = json.loads(selection_path.read_bytes())
    require(selection["schema"] == "lab122-public-selection-v1" and not selection["confirmation_results_used"], "development-only selection required")
    cohort = selection["cohort"]
    current_sources_match(cohort)
    require(torch.cuda.get_device_name(0) in cohort["device_names"], "confirmation device differs from recorded study")
    prepared = verify_prepared(args.prepared, cohort["prepared_manifest_sha256"])
    validate_selection(selection)
    candidates = {"base": selection["baseline"]}
    aliases = {"baseline": "base"}
    for method, entries in selection["selected_checkpoints"].items():
        require(method in ["full", "lora"], "selection method")
        for entry in entries:
            key = "base" if entry["checkpoint"]["step"] == 0 else entry["checkpoint"]["sha256"]
            candidates.setdefault(key, entry)
            aliases[f"{method}-{entry['seed']}"] = key
    for entry in candidates.values():
        verify_file(entry["checkpoint"])
        require(entry["identity"]["cohort"] == cohort, "selected checkpoint cohort")
    output.mkdir(parents=True)
    write_json(output/"binding-before-confirmation.json", {
        "selection": identity(selection_path), "cohort": cohort,
        "candidates": candidates, "aliases": aliases,
        "confirmation_source_sha256": digest_file(Path(__file__)),
        "scope": "bind before parsing confirmation rows; earlier file hashes are provenance checks, not scoring",
    })
    try:
        datasets = {role: read_rows(prepared, role) for role in ["new-confirmation", "old-confirmation"]}
        decoder = ByteVocabulary(args.model_dir)
    except Exception as error:
        write_json(output/"preparation-failure.json", {"error": repr(error), "optimizer_updates": 0})
        raise
    def load_candidate(entry):
        trial = entry["identity"]
        state, _ = read_checkpoint(entry["checkpoint"]["path"], entry["checkpoint"]["sha256"])
        require(state["identity"] == trial and state["step"] == entry["checkpoint"]["step"], "selected state identity")
        model, _ = build_model(args.model_dir, trial["method"], trial["seed"])
        load_weights(model, state["weights"], trial["method"], state["step"])
        return model
    result = score_candidates(candidates, aliases, datasets, decoder, "cuda:0", output,
                              args.selection_sha, load_candidate)
    print(json.dumps({"unique_models": result["scored_unique_models"], "aliases": len(aliases), "optimizer_updates": 0}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selection", required=True)
    parser.add_argument("--selection-sha", required=True)
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--prepared", required=True)
    parser.add_argument("--output", required=True)
    run(parser.parse_args())
