"""Run authored classification pages, boundary tests and recompute saved histories."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import csv
import importlib.util
import json
import math
import re
import subprocess
import sys
import warnings

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
lab = ROOT / "labs/09-classification"
spec = importlib.util.spec_from_file_location("authored_classification", lab / "classification.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
pages = [ROOT / "docs/zh-cn/course/03-math-ml" / name for name in (
    "binary-classification-logistic-regression.md",
    "multiclass-softmax-cross-entropy.md",
)]
report = {
    "date": "2026-09-19", "python": sys.version.split()[0], "numpy": np.__version__,
    "examples": [], "checks": [],
    "not_checked": [
        "No macOS/Linux shell execution or fresh environment installation",
        "No real-world language understanding, calibration or hardware throughput evaluation",
        "Root owns final site build, formulas, mobile reading and search checks",
    ],
}
for page in pages:
    text = page.read_text(encoding="utf-8")
    prose = re.sub(r"```.*?```", "", text, flags=re.S)
    assert len(re.findall(r"^# ", prose, re.M)) == 1
    assert text.count("<details>") == text.count("</details>")
    assert text.count("<summary>查看答案</summary>") == 6
    assert len(re.findall(r"^```", text, re.M)) % 2 == 0
    for index, code in enumerate(re.findall(r"```python\n(.*?)\n```", text, re.S), 1):
        namespace = {}
        output = StringIO()
        with warnings.catch_warnings(), redirect_stdout(output):
            warnings.simplefilter("error")
            exec(compile(code, f"{page.name}:block{index}", "exec"), namespace)
        if "w" in namespace and "valid_loss" in namespace:
            assert math.isclose(namespace["loss"], 0.033777, abs_tol=5e-7)
            assert math.isclose(namespace["valid_loss"], 0.003927, abs_tol=5e-7)
        if "W" in namespace and "valid_loss" in namespace:
            assert math.isclose(namespace["loss"], 0.056719, abs_tol=5e-7)
            assert math.isclose(namespace["valid_loss"], 0.014612, abs_tol=5e-7)
        report["examples"].append({
            "page": str(page.relative_to(ROOT)), "block": index, "stdout": output.getvalue()
        })
    for target in re.findall(r"\]\(([^)]+)\)", text):
        if target.startswith(("https://", "http://", "#")):
            continue
        local = target.split("#")[0]
        path = ROOT / "docs/public" / local.lstrip("/") if local.startswith("/images/") else page.parent / local
        if not path.suffix:
            path = path.with_suffix(".md")
        assert path.exists(), (page.name, target)
    report["checks"].append(f"{page.name}: headings/fences/exercise blocks/links pass")
assert len(report["examples"]) == 8
run = subprocess.run([sys.executable, "-X", "utf8", "check_examples.py"], cwd=lab,
                     capture_output=True, text=True, encoding="utf-8", check=True)
assert "Ran 19 tests" in run.stderr and "\nOK\n" in run.stderr
report["checks"].append({"script": "check_examples.py", "stdout": run.stdout, "stderr": run.stderr})

runs = (
    ("binary", "math-foundations-classification-binary-stable-run-20260919"),
    ("multiclass", "math-foundations-classification-multiclass-run-20260919"),
)
for mode, directory in runs:
    source = ROOT / "research/reading" / directory
    metadata = json.loads((source / "run.json").read_text(encoding="utf-8"))
    with (source / "history.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 401 and metadata["configuration"]["steps"] == 400
    assert metadata["records"] == module.RECORDS
    assert metadata["keywords"] == [list(group) for group in module.KEYWORDS]
    x, y = module.dataset("train", mode)
    xv, yv = module.dataset("valid", mode)
    for step, row in enumerate(rows):
        assert int(row["step"]) == step
        theta = np.array(json.loads(row["parameters"]))
        for prefix, inputs, labels in (("train", x, y), ("validation", xv, yv)):
            # Independent moderate-logit formulas on these actual small runs.
            if mode == "binary":
                z = inputs @ theta[:3] + theta[3]
                p = 1 / (1 + np.exp(-z))
                loss = float(-(labels*np.log(p)+(1-labels)*np.log1p(-p)).mean())
                accuracy = float(np.mean((p >= 0.5) == labels))
            else:
                z = inputs @ theta[:9].reshape(3, 3) + theta[9:]
                p = np.exp(z) / np.exp(z).sum(axis=1, keepdims=True)
                loss = float(-np.log(p[np.arange(len(labels)), labels]).mean())
                accuracy = float(np.mean(p.argmax(axis=1) == labels))
            assert math.isclose(float(row[f"{prefix}_loss"]), loss, rel_tol=1e-11, abs_tol=1e-12)
            assert float(row[f"{prefix}_accuracy"]) == accuracy
    report["checks"].append(f"{directory}: all 401 rows recomputed from saved parameters and data")

features = module.features(["请用 Python 代码解释计算过程", "请解释不用 Python 代码计算的原因"])
np.testing.assert_array_equal(features, [[1, 1, 2], [1, 1, 2]])
report["checks"].append("Counterexample actually encodes two intentions to identical [1,1,2]")
target = ROOT / "research/reading/math-foundations-classification-validation.json"
target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("Verified 8 article blocks, 19 lab checks and 802 persisted rows")
