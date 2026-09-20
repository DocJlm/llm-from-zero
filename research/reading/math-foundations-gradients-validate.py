"""Execute only authored 307-309 blocks and deterministic lab08 validation."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import csv
import json
import math
import re
import subprocess
import sys
import tempfile
import warnings

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
PAGES = [ROOT / "docs/zh-cn/course/03-math-ml" / name for name in (
    "derivatives-and-gradients.md",
    "chain-rule-computation-graphs.md",
    "linear-regression-gradient-descent.md",
)]
report = {
    "date": "2026-09-19",
    "python": sys.version.split()[0],
    "numpy": np.__version__,
    "examples": [],
    "checks": [],
    "not_checked": [
        "No macOS/Linux shell execution or fresh environment installation",
        "No full model training, GPU performance or real learner generalization claim",
        "Root owns final website build, Mermaid and mobile-browser acceptance",
    ],
}
for page in PAGES:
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
        if "branch_loss_and_gradient" in namespace:
            assert namespace["branch_loss_and_gradient"](2.0) == (100.0, 140.0)
        if "steps" in namespace:
            assert namespace["steps"] == 600
            np.testing.assert_allclose([namespace["w"], namespace["b"]],
                                       [1.9, 1.05], rtol=0, atol=3e-6)
            assert math.isclose(namespace["train_loss"], 0.1625, abs_tol=1e-10)
        report["examples"].append({
            "page": str(page.relative_to(ROOT)),
            "block": index,
            "stdout": output.getvalue(),
        })
    for target in re.findall(r"\]\(([^)]+)\)", text):
        if target.startswith(("https://", "http://", "#")):
            continue
        local_target = target.split("#")[0]
        path = (ROOT / "docs/public" / local_target.lstrip("/")
                if local_target.startswith("/images/") else page.parent / local_target)
        if not path.suffix:
            path = path.with_suffix(".md")
        assert path.exists(), (page.name, target)
    for graph in re.findall(r"```mermaid\n(.*?)\n```", text, re.S):
        assert "accTitle:" in graph and "accDescr:" in graph
    report["checks"].append(f"{page.name}: headings/fences/exercise blocks/links pass")

assert len(report["examples"]) == 13
lab = ROOT / "labs/08-gradient-regression"
for command in (["check_examples.py"], ["gradient_regression.py"],
                ["gradient_regression.py", "--learning-rate", "0.2", "--steps", "1"]):
    run = subprocess.run(
        [sys.executable, "-X", "utf8", *command], cwd=lab, capture_output=True,
        text=True, encoding="utf-8", check=True,
    )
    if command == ["check_examples.py"]:
        assert "Ran 17 tests" in run.stderr and "\nOK\n" in run.stderr
    report["checks"].append({
        "command": command,
        "returncode": run.returncode,
        "stdout": run.stdout,
        "stderr": run.stderr,
    })

with tempfile.TemporaryDirectory() as directory:
    saved = Path(directory) / "saved"
    command = [sys.executable, "-X", "utf8", "gradient_regression.py",
               "--steps", "3", "--output-dir", str(saved)]
    first = subprocess.run(command, cwd=lab, capture_output=True, text=True,
                           encoding="utf-8", check=True)
    original_csv = (saved / "history.csv").read_bytes()
    second = subprocess.run(command, cwd=lab, capture_output=True, text=True,
                            encoding="utf-8")
    assert second.returncode == 2
    assert original_csv == (saved / "history.csv").read_bytes()
    report["checks"].append("CLI new-directory save succeeded; repeat refused without overwrite")

actual_run = ROOT / "research/reading/math-foundations-gradients-run-20260919"
with (actual_run / "history.csv").open(encoding="utf-8", newline="") as handle:
    rows = list(csv.DictReader(handle))
assert len(rows) == 601
metadata = json.loads((actual_run / "run.json").read_text(encoding="utf-8"))
assert metadata["configuration"]["steps"] == 600
x = np.array([r["question_count"] for r in metadata["records"] if r["split"] == "train"])
y = np.array([r["duration_minutes"] for r in metadata["records"] if r["split"] == "train"])
xv = np.array([r["question_count"] for r in metadata["records"] if r["split"] == "valid"])
yv = np.array([r["duration_minutes"] for r in metadata["records"] if r["split"] == "valid"])
for expected_step, row in enumerate(rows):
    assert int(row["step"]) == expected_step
    w, b = float(row["w"]), float(row["b"])
    assert math.isclose(float(row["train_mse"]), float(np.mean((w*x+b-y)**2)),
                        rel_tol=1e-12, abs_tol=1e-12)
    assert math.isclose(float(row["validation_mse"]), float(np.mean((w*xv+b-yv)**2)),
                        rel_tol=1e-12, abs_tol=1e-12)
report["checks"].append("601 persisted rows independently recomputed from saved data and parameters")
report["saved_run"] = str(actual_run.relative_to(ROOT))
target = ROOT / "research/reading/math-foundations-gradients-validation.json"
target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("Verified 13 article blocks, 17 lab checks, CLI no-overwrite and 601 saved rows")
