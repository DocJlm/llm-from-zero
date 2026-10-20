"""A targeted counterexample: rank-local means are wrong when target counts differ."""
from pathlib import Path
import hashlib
import importlib.util
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/122-capability-project"
OUT = ROOT / "research/capability-project-public-intake-v1"
OUT.mkdir(exist_ok=True)
DEST = OUT / "unequal-rank-gradients.json"
assert not DEST.exists()
sys.path.insert(0, str(LAB))
import torch
from test_public_foundations_v1 import tiny, fixtures
from public_steps_v1 import loss_sum, rank_rows

sources = [LAB/"test_public_foundations_v1.py", LAB/"public_steps_v1.py", Path(__file__).resolve()]
(OUT/"unequal-rank-inputs.json").write_text(json.dumps(
    [{"path": p.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in sources],
    indent=2)+"\n", encoding="utf-8")
torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)
data = fixtures()
for i, row in enumerate(data):
    row["labels"][-3] = 7 if i % 4 == 0 else -100
    row["target_tokens"] = sum(v != -100 for v in row["labels"])
counts = [sum(r["target_tokens"] for r in rank_rows(data, rank, 2)) for rank in [0, 1]]
assert counts == [20, 16]
reference = tiny()
loss, total = loss_sum(reference, data, pad_id=127)
(loss/total).backward()
gold = [p.grad.clone() for p in reference.parameters()]
correct, wrong = [], []
for rank in [0, 1]:
    part = rank_rows(data, rank, 2)
    good, bad = tiny(), tiny()
    loss, count = loss_sum(good, part, pad_id=127)
    (loss*2/total).backward()
    correct.append([p.grad.clone() for p in good.parameters()])
    loss, _ = loss_sum(bad, part, pad_id=127)
    (loss/count).backward()
    wrong.append([p.grad.clone() for p in bad.parameters()])
good_error = max((g-(a+b)/2).abs().max().item() for g, a, b in zip(gold, *correct))
bad_error = max((g-(a+b)/2).abs().max().item() for g, a, b in zip(gold, *wrong))
assert good_error <= 2e-5 and bad_error > 1e-5, (good_error, bad_error)
result = {
    "passed": True, "scope": "two rank gradients simulated in one CPU process, no collective/GPU",
    "tiny_random_model_parameters": 22720, "rank_target_counts": counts, "global_targets": total,
    "correct_ddp_average_adjusted_max_gradient_error": good_error,
    "incorrect_mean_of_rank_means_max_gradient_error": bad_error,
    "backward_calls": 5, "optimizer_steps": 0, "pretrained_weights_loaded": False,
    "prior_nine_checks_retained": True,
    "why_added": "The first fixture had unequal microbatch counts but equal rank totals19/19; this20/16 case directly tests unequal-rank normalization.",
}
DEST.write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
print(json.dumps(result))
