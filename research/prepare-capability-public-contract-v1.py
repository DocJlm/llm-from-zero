from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/122-capability-project"


def write(name, value):
    with (LAB / name).open("xb") as f:
        f.write((json.dumps(value, ensure_ascii=False, indent=2)+"\n").encode())


sources = json.loads((ROOT / "research/manifests/capability-project-public-runtime-v1.json").read_bytes())
old = json.loads((LAB / "source-lock-v1.json").read_bytes())
tokenizer_files = [{**row, "filename": Path(row["path"]).name} for row in sources["files"] if "/tokenizer/" in row["path"]]
write("public-source-lock-v1.json", {
    "schema": "lab122-public-source-lock-v1", "repository": "Qwen/Qwen3-0.6B",
    "revision": sources["model_revision"], "tokenizer_files": tokenizer_files,
    "weight_artifact": old["model"]["weight_artifact"],
    "weight_bytes_verified": False, "weight_downloaded": False,
    "runtime_sources": [row for row in sources["files"] if "/tokenizer/" not in row["path"]],
})
write("public-contract-v1.json", {
    "schema": "lab122-public-execution-v1", "date": "2026-10-21",
    "parent_contract_sha256": hashlib.sha256((LAB / "contract-v1.json").read_bytes()).hexdigest(),
    "prepared_manifest_sha256": "d6590eafbeb5a11cd8033ec93cd7d3c6b3e60d897e7043ebff11260261e24163",
    "status_at_freeze": "before pretrained model load or research scoring",
    "dependency_change": {
        "previous_design": {"transformers": "4.57.1", "peft": "0.17.1"},
        "runtime": {"transformers": "4.57.3", "tokenizers": "0.22.1", "torch_base_version": "2.9.1"},
        "peft_runtime_dependency": False,
        "reason": "use existing verified environment and an original ordinary-Linear LoRA implementation; no shared dependency installation",
        "scientific_conditions_changed": False,
        "format": "lab122-direct-lora-v1, not a PEFT adapter package",
        "before_any_pretrained_effect_results": True,
    },
    "implementation": {
        "attention": "eager", "use_cache": False, "trust_remote_code": False,
        "local_files_only": True, "device_map": None,
        "parameter_dtype": "float32", "cuda_autocast_dtype": "bfloat16",
        "single_shift": "provide input_ids=full_ids[:-1] and own labels=full_labels[1:]; never pass labels to model",
        "padding": "right, explicit attention mask, ignored target -100",
        "answer_template": "non-thinking generation prefix must be an exact token prefix of completed assistant chat",
        "end": "strip exactly one terminal newline after im_end; supervise answer body and im_end only",
        "invalid_generated_ids": "preserve all IDs; all added protocol tokens other than terminal im_end and unmapped output rows are invalid",
        "raw_text": "invert original ByteLevel vocabulary to bytes, then strict UTF8; no replacement preview as answer",
        "default_weight_download": False,
    },
    "training": {
        "world_sizes": [1, 2, 4, 8], "global_batch": 16, "microbatch_per_rank": 1,
        "ddp_backend": "nccl", "ddp_average_correction": "backward(local_nll_sum * world_size / global_target_count)",
        "no_sync": "all but last local microbatch in each optimizer update",
        "rank_partition": "one fixed global 16-row batch, interleave rows by rank",
        "validation": "rank0 uses unwrapped module, all other ranks wait at barriers; never invoke DDP forward on rank0 only",
        "rng": "fixed CPU permutation generator plus per-rank CPU and current CUDA RNG",
        "checkpoint": "completed-update boundary, per-rank RNG and common model/Adam/sampler/history, same world size on resume",
        "large_model_paths": "reader outputs in existing ignored labs/runs/; weights in labs/data/downloads/",
        "rank_failure": "launcher must terminate remaining ranks; partial directory is not a completed checkpoint",
    },
    "scope": "same dataset, seeds, learning rates, rank/alpha/modules and budgets as parent contract; public research execution remains opt-in and unperformed",
})
print(json.dumps({"contracts_written": 2, "tokenizer_files": len(tokenizer_files), "weights_downloaded": False}))
