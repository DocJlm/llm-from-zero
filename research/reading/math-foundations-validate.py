"""Run only the authored mathematical examples and lab05, not training jobs."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import json
import re
import subprocess
import sys

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
PAGE_DIR = ROOT / "docs/zh-cn/course/03-math-ml"
PAGES = [
    PAGE_DIR / "tables-vectors-matrices-tensors.md",
    PAGE_DIR / "numpy-shapes-axes-broadcasting.md",
    PAGE_DIR / "dot-products-linear-maps.md",
]
report = {
    "date": "2026-09-19",
    "python": sys.version.split()[0],
    "numpy": np.__version__,
    "examples": [],
    "checks": [],
    "not_checked": [
        "No macOS/Linux shell execution",
        "No model training, GPU performance or prediction-quality evaluation",
        "Root agent owns final site build and mobile-browser acceptance",
    ],
}
for page in PAGES:
    text = page.read_text(encoding="utf-8")
    assert len(re.findall(r"^# ", text, re.M)) == 1
    assert len(re.findall(r"^```", text, re.M)) % 2 == 0
    assert text.count("<details>") == text.count("</details>")
    for index, code in enumerate(re.findall(r"```python\n(.*?)\n```", text, re.S), 1):
        ns = {}
        output = StringIO()
        with redirect_stdout(output):
            exec(compile(code, f"{page.name}:example{index}", "exec"), ns)
        report["examples"].append({
            "page": str(page.relative_to(ROOT)),
            "example": index,
            "stdout": output.getvalue(),
        })
    for target in re.findall(r"\]\(([^)]+)\)", text):
        if target.startswith(("https://", "http://", "#")):
            continue
        path = page.parent / target.split("#")[0]
        if not path.suffix:
            path = path.with_suffix(".md")
        assert path.exists(), (page, target)
    report["checks"].append(f"{page.name}: headings/fences/details/relative links pass")

assert len(report["examples"]) == 25
for script in ("array_shapes.py", "check_examples.py"):
    run = subprocess.run(
        [sys.executable, "-X", "utf8", str(ROOT / "labs/05-array-shapes" / script)],
        cwd=ROOT / "labs/05-array-shapes",
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    if script == "check_examples.py":
        assert "Ran 12 tests" in run.stderr and "\nOK\n" in run.stderr
    report["checks"].append({
        "script": script,
        "cwd": "labs/05-array-shapes",
        "returncode": run.returncode,
        "stdout": run.stdout,
        "stderr": run.stderr,
    })

out_path = ROOT / "research/reading/math-foundations-validation.json"
out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Verified {len(report['examples'])} article examples and lab05's 12 checks")
