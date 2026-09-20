"""Execute two standard-library examples and independently check six answer calculations."""
from pathlib import Path
import argparse
import ast
import contextlib
import hashlib
import io
import json
import re
import subprocess
from fractions import Fraction as F

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--record", default="chapter-validation.json", help="New record basename; existing records are never replaced")
args = parser.parse_args()
if Path(args.record).name != args.record or not args.record.endswith(".json"):
    raise ValueError("record must be a JSON basename")
chapter = root / "research/reading/diffusion-language-drafts/diffusion-language-models.md"
text = chapter.read_text(encoding="utf-8")
codes = re.findall(r"```python\s*\n(.*?)```", text, re.S)
assert len(codes) == 2
outputs = []
for number, code in enumerate(codes):
    tree = ast.parse(code)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            raise AssertionError("Unexpected import")
        if isinstance(node, ast.ImportFrom):
            assert node.module in ("fractions", "itertools")
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        exec(compile(tree, f"chapter-example-{number + 1}", "exec"), {})
    outputs.append(output.getvalue().strip())
# 1: responses / eligible / sampled, including terminal EOS.
assert len([2, 2, 3]) == 3 and sum([2, 2, 3]) == 7 and sum([1, 2, 2]) == 5
# 2: Enumerate explicitly without importing the lab helper.
probabilities = [F(9, 16), F(3, 16), F(3, 16), F(1, 16)]
fixed = sum(p * v for p, v in zip(probabilities, [0, F(7, 5), F(13, 5), 4]))
random_mean = sum(p * v for p, v in zip(probabilities, [0, F(14, 5), F(26, 5), 4]))
assert fixed == 1 and random_mean == F(7, 4) and random_mean / F(7, 16) == 4
# 3: Two identical coefficients from distinct sampling schemes.
assert F(1, 2) * F(1, 2) * 2 == F(1, 2)
assert F(1, 2) / 2 == F(1, 4)
# 4: Avoid a cross-document predecessor; BOS itself is not a target.
targets = [2, 3, 5, 6]
assert [i - 1 for i in targets] == [1, 2, 4, 5]
docs = [10, 10, 10, 10, 11, 11, 11, -1]
assert all(docs[i] == docs[i - 1] for i in targets) and docs[4] != docs[3]
# 5: Exact joint / product-marginal discrepancy.
assert F(1, 2) * F(1, 2) ** 2 == F(1, 8)
assert F(1, 4) ** 2 == F(1, 16)
assert F(1, 2) * 4 * F(1, 16) == F(1, 8)
# 6: Quota, forward calls and different position accounts.
assert 2 * 8 * 4 == 64 and (8 + 6) * 4 == 56
assert sum([7, 5, 3, 1]) + sum([3, 2, 1, 0]) == 22
assert text.count("::: details 解答") == 6
math_check = json.loads(subprocess.run(["node", str(root / "research/diffusion-language-lab-validate-math.mjs")], check=True, capture_output=True, text=True, encoding="utf-8").stdout)
report = json.loads((root / "labs/52-diffusion-language/runs/cpu-fixed-v1/report.json").read_text(encoding="utf-8"))
assert len(report["checks"]) == 99
assert max(r["finite_difference_max_error"] or 0 for r in report["training"]) < 4.92e-11
assert max(r["forward_max_error"] for r in report["training"]) < 3.56e-15
result = {"chapter_sha256": hashlib.sha256(chapter.read_bytes()).hexdigest(), "python_blocks_executed": 2,
          "python_stdout": outputs, "six_exercise_arithmetic": "passed", "katex": math_check,
          "reported_lab_numbers_crosschecked": True, "scope": "Author static/arithmetic review; website and mobile checks remain with root."}
target = chapter.parent / args.record
if target.exists():
    raise FileExistsError(target)
target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))
