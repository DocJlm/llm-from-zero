"""Execute every authored block in the fixed CPU environment and audit saved values."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import hashlib
import json
import math
import re
import subprocess
import sys
import warnings
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
pages = [ROOT / "docs/zh-cn/course/04-neural-networks" / name for name in (
    "two-layer-representations.md", "torch-tensors.md", "autograd.md")]
saved_path = ROOT / "research/reading/torch-foundations-run-20260919/report.json"
saved = json.loads(saved_path.read_text(encoding="utf-8"))
assert torch.__version__ == "2.8.0+cpu"
assert np.__version__ == "2.5.3"
report = {
    "date": "2026-09-19", "python": sys.version.split()[0],
    "torch": torch.__version__, "numpy": np.__version__,
    "examples": [], "checks": [],
    "exercise_review": {
        "automated": "counts 18 balanced answer containers, not correctness proof",
        "manual": "author recalculated and read all 18 answers; root independently read all three chapters and answers",
    },
    "not_checked": [
        "No GPU, macOS/Linux execution or fresh environment installation",
        "No trained XOR network, long training run or real-world task evaluation",
        "Root handles plots, shared build, formulas and browser/mobile QA",
        "No claim to read the full PyTorch docs, referenced external papers or linked C++ implementation",
    ],
}
all_ids = set()
for p in (ROOT / "docs/zh-cn").rglob("*.md"):
    match = re.search(r"^id:\s*(.+)$", p.read_text(encoding="utf-8"), re.M)
    if match:
        all_ids.add(match.group(1).strip())
torch.set_num_threads(1)
for page_index, page in enumerate(pages):
    text = page.read_text(encoding="utf-8")
    prose = re.sub(r"\x60\x60\x60.*?\x60\x60\x60", "", text, flags=re.S)
    assert len(re.findall(r"^# ", prose, re.M)) == 1
    assert text.count("<details>") == text.count("</details>") == 6
    assert text.count("<summary>查看解答</summary>") == 6
    assert len(re.findall(r"^\x60\x60\x60", text, re.M)) % 2 == 0
    front = text.split("---", 2)[1]
    for ident in re.findall(r"^\s*- (?:id: )?(course-[a-z0-9-]+)$", front, re.M):
        assert ident in all_ids, ident
    for target in re.findall(r"\]\(([^)]+)\)", text) + re.findall(r"^\s+link:\s*(\S+)", front, re.M):
        if target.startswith(("https://", "http://", "#")):
            continue
        target = target.split("#")[0]
        local = ROOT / "docs/public" / target.lstrip("/") if target.startswith("/images/") else page.parent / target
        if not local.suffix:
            local = local.with_suffix(".md")
        assert local.exists(), (page.name, target)
    for i, code in enumerate(re.findall(r"\x60\x60\x60python\n(.*?)\n\x60\x60\x60", text, re.S), 1):
        namespace = {}
        output = StringIO()
        with warnings.catch_warnings(), redirect_stdout(output):
            warnings.simplefilter("error")
            exec(compile(code, f"{page.name}:block{i}", "exec"), namespace)
        if page_index == 0 and i == 1:
            np.testing.assert_array_equal(namespace["merged_W"][:, 0], [-1, 2])
            np.testing.assert_array_equal(namespace["one_step"][:, 0], [4.5, 3.5, 6.5, 5.5])
        if page_index == 0 and i == 2:
            np.testing.assert_array_equal(namespace["predicted"], [0, 1, 1, 0])
        if page_index == 1 and i == 1:
            assert namespace["X"].shape == (4, 2)
            assert namespace["X"].dtype == torch.float64
        if page_index == 1 and i == 2:
            assert namespace["predicted"].tolist() == [0, 1, 1, 0]
        if page_index == 1 and i == 3:
            assert namespace["shared"].tolist() == [9, 8, 7]
            assert namespace["copied"].tolist() == [1, 2, 3]
        if page_index == 1 and i == 4:
            assert namespace["flat"].tolist() == [0, 3, 1, 4, 2, 5]
        if page_index == 1 and i == 5:
            assert namespace["flat"].tolist() == [0, 2, 4, 6, 8, 10]
        if page_index == 2 and i == 1:
            assert namespace["w"].grad.item() == 42
        if page_index == 2 and i == 2:
            assert namespace["x"].grad.item() == 140
            assert math.isclose(namespace["numerical"], 140, abs_tol=1e-6)
        if page_index == 2 and i == 3:
            assert output.getvalue().splitlines() == ["第一次： 4.0", "未清零的第二次： 8.0", "清零后： 4.0", "设为 None 后： 4.0"]
        if page_index == 2 and i == 4:
            assert namespace["x"].grad.item() == 8
            assert not namespace["untracked"].requires_grad
            assert namespace["explicitly_requested"].requires_grad
        if page_index == 2 and i == 5:
            assert namespace["w"].item() == 2.5
            assert namespace["b"].item() == .675
            assert math.isclose(namespace["new_loss"].item(), 3.093125, abs_tol=1e-12)
        if page_index == 2 and i == 6:
            assert namespace["x"].grad.tolist() == [2, 12]
        report["examples"].append({"page": str(page.relative_to(ROOT)), "block": i, "stdout": output.getvalue()})
assert len(report["examples"]) == 13
tests = subprocess.run(
    [sys.executable, "-X", "utf8", "check_examples.py"],
    cwd=ROOT / "labs/12-torch-basics", capture_output=True, text=True,
    encoding="utf-8", check=True)
assert "Ran 23 tests" in tests.stderr and "\nOK\n" in tests.stderr
report["checks"].append({"lab_tests": tests.stderr})
assert saved["environment"]["script_sha256"] == hashlib.sha256(
    (ROOT / "labs/12-torch-basics/torch_basics.py").read_bytes()).hexdigest()

# Reconstruct the hand network using plain Python indexing and sums.
xor = saved["xor"]
params = xor["parameters"]
before, hidden, logits = [], [], []
for point in xor["points"]:
    row = [sum(point[k] * params["W1"][k][j] for k in range(2)) + params["b1"][j]
           for j in range(2)]
    activated = [max(0, value) for value in row]
    output = sum(activated[j] * params["W2"][j][0] for j in range(2)) + params["b2"][0]
    before.append(row)
    hidden.append(activated)
    logits.append(output)
assert before == xor["before_relu"]
assert hidden == xor["hidden"]
assert logits == xor["logits"] == [-1, 1, 1, -1]
assert [int(v >= 0) for v in logits] == xor["predicted"] == [0, 1, 1, 0]
assert not xor["training_performed"]
assert sum(len(row) for row in params["W1"]) + len(params["b1"]) + sum(len(row) for row in params["W2"]) + len(params["b2"]) == 9
report["checks"].append("Saved XOR raw inputs/hand weights/intermediates/logits independently reconstructed without torch")

regression = saved["regression"]
x, y, rate = regression["x"], regression["y"], regression["learning_rate"]
initial, after = regression["initial"], regression["after_one_update"]
residual = [initial["w"] * v + initial["b"] - target for v, target in zip(x, y)]
loss = sum(value * value for value in residual) / len(y)
gw = 2 * sum(error * value for error, value in zip(residual, x)) / len(y)
gb = 2 * sum(residual) / len(y)
assert (loss, gw, gb) == (initial["loss"], initial["w_grad"], initial["b_grad"]) == (54.75, -50, -13.5)
assert after["w"] == initial["w"] - rate * gw
assert after["b"] == initial["b"] - rate * gb
new_loss = sum((after["w"] * value + after["b"] - target) ** 2 for value, target in zip(x, y)) / len(y)
assert math.isclose(after["loss"], new_loss, abs_tol=1e-12)
assert regression["updates_performed"] == 1
assert saved["chain"]["w_grad"] == 2 * 7 * 3 == 42
assert saved["branch"]["gradient"] == 2 * 10 * (4 + 3) == 140
assert saved["accumulation"]["gradients"] == [4, 8, 4, 4]
assert saved["detach"]["detached_gradient"] == 4
assert saved["detach"]["cloned_gradient"] == 8
assert saved["vector_backward"]["gradient"] == [
    2 * value * seed for value, seed in zip(saved["vector_backward"]["x"], saved["vector_backward"]["upstream"])]
assert saved["storage"]["after_two_writes"]["numpy"] == [9, 8, 3]
assert saved["layout"]["T_reshape"] == [0, 3, 1, 4, 2, 5]
report["checks"].append("Saved chain/branch/VJP/accumulation and one regression update checked against hand arithmetic")
report["saved_report_sha256"] = hashlib.sha256(saved_path.read_bytes()).hexdigest()
target = ROOT / "research/reading/torch-foundations-validation.json"
target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("Verified 13 independent article blocks, 23 lab checks and saved hand-network/gradient/update outputs.")
print("Counted 18 answer containers; mathematical correctness remains separately recorded manual review.")

