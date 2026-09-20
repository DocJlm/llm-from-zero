"""Independent Torch calculus and actual chapter snippet checks; no language model."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re

import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
fixture_path = ROOT / "research/reading/reward-intro-fixture.json"
report_path = ROOT / "research/reading/reward-intro-results.json"
chapter_path = ROOT / "research/reading/preference-drafts/preferences-and-reward-models.md"
fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
saved = json.loads(report_path.read_text(encoding="utf-8"))
assert hashlib.sha256(fixture_path.read_bytes()).hexdigest() == saved["fixture_sha256"]
assert saved["fixture_sha256"] == "322b3ae1fb9a4ebee61991d020317079142306cf9de2ae469815d2ef13a268b4"

dtype = torch.float64
w = torch.tensor(fixture["initial_weights"], dtype=dtype, requires_grad=True)
b = torch.tensor(fixture["initial_bias"], dtype=dtype, requires_grad=True)
features = {a["id"]: torch.tensor(a["features"], dtype=dtype, requires_grad=True)
            for group in fixture["groups"] for a in group["answers"]}
rewards = {key: value @ w + b for key, value in features.items()}
group_losses, all_losses = [], []
for group in fixture["groups"]:
    margins = torch.stack([rewards[left] - rewards[right] for left, right, _ in group["pairs"]])
    labels = torch.tensor([q for _, _, q in group["pairs"]], dtype=dtype)
    losses = F.binary_cross_entropy_with_logits(margins, labels, reduction="none")
    group_losses.append(losses.mean())
    all_losses.extend(losses.unbind())
loss = torch.stack(group_losses).mean()
loss.backward()
expected = saved["grouped_before"]
errors = [abs(float(loss.detach()) - expected["loss"])]
errors.extend(abs(actual - target) for actual, target in zip(w.grad.tolist(), expected["gradients"]["w"]))
errors.append(abs(float(b.grad) - expected["gradients"]["b"]))
for key, value in features.items():
    errors.extend(abs(actual - target) for actual, target in zip(value.grad.tolist(), expected["gradients"]["features"][key]))
assert len(errors) == 14 and max(errors) < 2e-15
flat = float(torch.stack(all_losses).mean().detach())
assert abs(flat - saved["flat_before"]["loss"]) < 2e-15
with torch.no_grad():
    next_w = w - fixture["learning_rate"] * w.grad
assert max(abs(a - v) for a, v in zip(next_w.tolist(), saved["after_state"]["w"])) < 2e-15

snippet_outputs = []
for block in re.findall(r"```python\n(.*?)```", chapter_path.read_text(encoding="utf-8"), re.S):
    capture = io.StringIO()
    with contextlib.redirect_stdout(capture):
        exec(compile(block, str(chapter_path), "exec"), {})
    snippet_outputs.append(capture.getvalue().strip())
assert snippet_outputs == [
    "0.622459 0.474077\n[-0.755081, -0.377541]\n[-0.075508, -0.037754]\n[0.075508, 0.037754]",
    "0.527603 0.478731\n[0.247246, 0.153516]",
]
result = {"kind": "root independent library calculus and actual snippet execution",
          "torch": torch.__version__, "dtype": "float64", "gradient_coordinates": 13,
          "forward_and_gradient_max_absolute_error": max(errors), "flat_loss": flat,
          "grouped_loss": float(loss.detach()), "next_weights": next_w.tolist(),
          "python_snippet_outputs": snippet_outputs,
          "sources": {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in [Path(__file__), fixture_path, report_path, chapter_path]},
          "scope": "No author evaluate or finite-difference helper imported; fixed two-feature arithmetic, not LLM or quality evaluation."}
out = ROOT / "research/reading/reward-root-check.json"
with out.open("x", encoding="utf-8", newline="\n") as handle:
    json.dump(result, handle, ensure_ascii=False, indent=2)
    handle.write("\n")
print(json.dumps({k: v for k, v in result.items() if k != "sources"}, ensure_ascii=False))
