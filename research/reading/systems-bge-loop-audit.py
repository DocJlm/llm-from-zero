"""Read-only deterministic arithmetic audit, not an upstream training execution."""
import json
from pathlib import Path

batch_sizes = [80, 80, 80, 80, 21]
pending = []
updates = []
for epoch in range(1, 11):
    for step, count in enumerate(batch_sizes):
        pending.append({"epoch": epoch, "microbatch": step + 1, "samples": count})
        if (step + 1) % 2 == 0:
            updates.append({
                "epoch": epoch,
                "trigger_microbatch": step + 1,
                "contributors": list(pending),
                "samples": sum(item["samples"] for item in pending),
                "sum_batch_mean_loss_weights": len(pending) / 2,
            })
            pending.clear()

result = {
    "scope": "Counts only the displayed control flow, assuming optimizer steps are not skipped by AMP. No model/optimizer/import from upstream is executed.",
    "source": "datawhalechina/self-llm@e0fe14a35123f5cab6d32cb9e716b571bf0994cf:models/BGE-M3-finetune-embedding-with-valid/01-train_embedding_with_validation.ipynb cells 5,7",
    "batches_per_epoch": batch_sizes,
    "epochs": 10,
    "accumulation_steps": 2,
    "scheduler_configured_steps": len(batch_sizes) * 10 // 2,
    "actual_update_opportunities": len(updates),
    "updates": updates,
    "unapplied_tail": pending,
    "saved_history_eval_count_after_final_epoch": 9,
    "expected_in_memory_eval_count_after_final_epoch": 10,
}
assert len(updates) == 20
assert updates[2]["samples"] == 181
assert updates[2]["sum_batch_mean_loss_weights"] == 1.5
assert pending == [{"epoch": 10, "microbatch": 5, "samples": 21}]
print(json.dumps(result, ensure_ascii=False, indent=2))
