"""Frozen-selection confirmation scoring; no fitting or selection from confirmation data."""
from pathlib import Path
import argparse
import json
import os
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
import torch
from task_v1 import require, paired_retention
from public_protocol_v1 import ByteVocabulary
from public_model_v1 import build_model
from public_io_v1 import (digest_file, identity, write_json, verify_file, current_sources_match,
                           verify_prepared, read_rows)
from public_engine_v1 import read_checkpoint, load_weights
from public_evaluate_v1 import evaluate_sets
from public_select_v1 import validate_selection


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
    datasets = {role: read_rows(prepared, role) for role in ["new-confirmation", "old-confirmation"]}
    decoder = ByteVocabulary(args.model_dir)
    device = torch.device("cuda:0")
    reports = {}
    try:
        for index, (key, entry) in enumerate(candidates.items()):
            trial = entry["identity"]
            state, _ = read_checkpoint(entry["checkpoint"]["path"], entry["checkpoint"]["sha256"])
            require(state["identity"] == trial and state["step"] == entry["checkpoint"]["step"], "selected state identity")
            model, _ = build_model(args.model_dir, trial["method"], trial["seed"])
            load_weights(model, state["weights"], trial["method"], state["step"])
            del state
            model.to(device)
            name = f"model-{index:02}"
            reports[key] = evaluate_sets(model, datasets, decoder, device, output/name,
                {"identity": trial, "step": entry["checkpoint"]["step"], "purpose": "confirmation",
                 "selection_sha256": args.selection_sha}, maximum=64)
            del model
            torch.cuda.empty_cache()
        base_file = next(e for e in json.loads(Path(reports["base"]["report"]["path"]).read_bytes())["records"]
                         if Path(e["path"]).stem == "old-confirmation")
        before = {r["id"]: r for r in [json.loads(line) for line in Path(base_file["path"]).read_bytes().splitlines()]}
        retention = {}
        for label, key in aliases.items():
            if label == "baseline":
                continue
            record_file = next(e for e in json.loads(Path(reports[key]["report"]["path"]).read_bytes())["records"]
                               if Path(e["path"]).stem == "old-confirmation")
            after = {r["id"]: r for r in [json.loads(line) for line in Path(record_file["path"]).read_bytes().splitlines()]}
            retention[label] = {task: paired_retention(
                {i: r["score"]["correct"] for i, r in before.items() if r["task"] == task},
                {i: r["score"]["correct"] for i, r in after.items() if r["task"] == task})
                for task in ["lookup", "copy"]}
        result = {"schema": "lab122-public-confirmation-v1", "selection_sha256": args.selection_sha,
                  "scored_unique_models": len(candidates), "aliases": aliases, "reports": reports,
                  "old_task_retention": retention, "reselection_performed": False,
                  "optimizer_updates": 0, "currency_cost": None}
        write_json(output/"report.json", result)
        print(json.dumps({"unique_models": len(candidates), "aliases": len(aliases), "optimizer_updates": 0}))
    except Exception as error:
        write_json(output/"failure.json", {"error": repr(error), "completed_models": list(reports),
                                          "reselection_performed": False})
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selection", required=True)
    parser.add_argument("--selection-sha", required=True)
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--prepared", required=True)
    parser.add_argument("--output", required=True)
    run(parser.parse_args())
