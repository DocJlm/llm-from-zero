"""Freeze the original inputs and plan before any Lab122 model execution."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/122-capability-project"


def write(name, value):
    path = LAB / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode())


contract = {
    "schema": "capability-project-contract-v1",
    "status_at_freeze": "design_before_data_execution_and_model_scoring",
    "question": "fixed-start full SFT versus LoRA, with new-task performance, old probes, abstention and resource costs",
    "parent_split": {"salt": "lab122-parent-split-v1", "train": 80, "validation": 20, "confirmation": 20},
    "parent_count": 120,
    "cpu_parent_counts": {"train": 12, "validation": 4, "confirmation": 4},
    "sum_cases": ["complete", "missing", "conflict", "same_duplicate", "irrelevant_conflict"],
    "old_tasks": ["lookup", "copy"],
    "templates": ["a", "b"],
    "score_schema": {"status": ["ok", "insufficient"], "value": "strict integer for ok, null for insufficient",
                     "extra_keys": False, "duplicate_keys": False, "normal_end_required": True},
    "cpu": {
        "model": {"layers": 2, "width": 32, "heads": 4, "context": 512, "vocab": 259},
        "expected_unique_parameters": 50144, "dtype": "float32",
        "base_seed": 1708001, "base_old_task_updates": 64, "base_batch": 8,
        "seeds": [17081, 17082, 17083], "adaptation_updates": 12, "batch": 8,
        "full_lr": 0.001, "lora_lr": 0.003,
        "lora": {"rank": 4, "alpha": 8, "dropout": 0.0, "bias": "none",
                 "targets": ["qkv", "attention_output", "expand", "contract"],
                 "expected_trainable_parameters": 4096},
        "selection": "fixed final step 12, no search",
        "observe_steps": [0, 4, 8, 12], "resume_check": {"method": "full", "seed": 17081, "prefix": 5, "tail": 7},
        "planned_total_optimizer_updates_including_base_and_resume": 148,
        "max_new_tokens": 64, "normal_end_id": 257,
        "scope": "original byte-decoder engineering only, not an estimate of Qwen effects",
    },
    "research": {
        "repository": "Qwen/Qwen3-0.6B", "revision": "c1899de289a04d12100db370d81485cdf75e47ca",
        "expected_unique_parameters_from_config": 596049920,
        "dependency_design": {"transformers": "4.57.1", "peft": "0.17.1",
                              "installation_performed": False, "runtime_compatibility_checked": False},
        "enable_thinking": False, "max_sequence_tokens": 1024, "max_new_tokens": 64,
        "normal_end_id": 151645, "decoding": "unconstrained greedy, no tools or post-hoc repair",
        "parameter_dtype": "float32", "autocast_dtype": "bfloat16",
        "optimizer": {"name": "AdamW", "betas": [0.9, 0.95], "eps": 1e-8, "weight_decay": 0.01,
                      "foreach": False, "clip_grad_norm": 1.0},
        "full_lrs": [1e-5, 5e-5], "lora_lrs": [1e-4, 5e-4], "seeds": [17081, 17082, 17083],
        "epochs": 3, "global_batch": 16, "updates_per_run": 150,
        "sample_presentations_per_run": 2400, "run_count": 12,
        "planned_optimizer_updates_excluding_checks": 1800,
        "schedule": "constant learning rate; no warmup search",
        "lora": {"rank": 8, "alpha": 16, "dropout": 0.0, "bias": "none",
                 "targets": ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
                 "init": "Kaiming-uniform A, zero B, no modules_to_save",
                 "expected_trainable_parameters": 5046272},
        "observe_steps": [0, 50, 100, 150],
        "selection": {
            "scope": "choose one common lr and step per method from mean over three paired training seeds on validation",
            "old_lookup_max_accuracy_drop": 0.05, "old_copy_max_accuracy_drop": 0.05,
            "new_answerable_max_unnecessary_refusal_rate": 0.05,
            "new_unanswerable_max_unsupported_answer_rate": 0.05,
            "order": ["eligible_guardrails", "highest_five_case_macro_accuracy",
                      "lowest_answer_content_nll", "earliest_step", "lowest_lr"],
            "none_eligible": "no replacement recommended; keep fixed final-step exploratory results without test-based selection",
        },
        "ddp_design": {"world_sizes": [1, 2, 4, 8], "microbatch_per_rank": 1,
                       "accumulation": [16, 8, 4, 2],
                       "loss_normalization": "global effective answer-token count per optimizer update",
                       "communication_executed": False},
    },
    "integrity": {
        "holdout_hidden_from_author": False, "natural_language_generalization_proved": False,
        "pretraining_contamination_ruled_out": False, "harmful_request_safety_measured": False,
        "default_weight_download": False, "default_cloud_gpu_cost": False,
        "upstream_snapshots_committed": False,
    },
}
write("contract-v1.json", contract)
names = ["amber", "birch", "cedar", "dune", "elm", "fern"]
parents = []
for i in range(120):
    parents.append({
        "id": f"g{i:03}", "keys": [names[(i + k) % 6] for k in range(3)],
        "values": [(7 * i + 3) % 47, (11 * i + 5) % 53, (13 * i + 7) % 59],
        "copy_value": i + 100,
    })
write("data/parents-v1.json", {
    "schema": "original-ledger-parents-v1", "provenance": "author-designed deterministic synthetic records",
    "author_has_seen_or_generated_all_splits": True, "license": "project LICENSE.md",
    "formula": "i=0..119; rotating six names; values (7i+3)%47,(11i+5)%53,(13i+7)%59; copy=i+100",
    "parents": parents,
})
source = json.loads((ROOT / "research/manifests/capability-project-sources-v1.json").read_text(encoding="utf-8"))
write("source-lock-v1.json", {
    "model": source["model"],
    "small_source_files": source["files"],
    "original_model_reference": {
        "path": "labs/121-small-lm-project/model_v1.py",
        "sha256": hashlib.sha256((ROOT / "labs/121-small-lm-project/model_v1.py").read_bytes()).hexdigest(),
        "scope": "architecture reuse planned; Lab121 training/results must not be rerun or overwritten",
    },
})
print(json.dumps({"parents": len(parents), "contract_frozen": True, "model_execution": False}))
