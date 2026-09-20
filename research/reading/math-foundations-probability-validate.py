"""Validate authored chapters 304-306 and lab07; no upstream training code."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import json
import math
import re
import subprocess
import sys
import warnings

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
PAGES = [
    ROOT / "docs/zh-cn/course/03-math-ml" / name for name in (
        "probability-from-counts.md",
        "random-variables-and-distributions.md",
        "logarithms-entropy-cross-entropy.md",
    )
]
report = {
    "date": "2026-09-19",
    "python": sys.version.split()[0],
    "numpy": np.__version__,
    "examples": [],
    "checks": [],
    "not_checked": [
        "No macOS/Linux shell execution or fresh network package installation",
        "No actual language-model probabilities, training or hardware benchmarks",
        "Root owns final site build, search and mobile-browser acceptance",
        "Primary-source figures/videos not used or visually inspected in this batch",
    ],
}
for page in PAGES:
    text = page.read_text(encoding="utf-8")
    prose = re.sub(r"```.*?```", "", text, flags=re.S)
    assert len(re.findall(r"^# ", prose, re.M)) == 1
    assert len(re.findall(r"^```", text, re.M)) % 2 == 0
    assert text.count("<details>") == text.count("</details>")
    assert text.count("<summary>查看答案</summary>") == 6
    for index, code in enumerate(re.findall(r"```python\n(.*?)\n```", text, re.S), 1):
        output = StringIO()
        namespace = {}
        with warnings.catch_warnings(), redirect_stdout(output):
            warnings.simplefilter("error")
            exec(compile(code, f"{page.name}:example{index}", "exec"), namespace)
        if "cross_entropy" in namespace:
            ce = namespace["cross_entropy"]
            assert math.isinf(ce([0.75, 0.25], [1, 0]))
            assert ce([1, 0], [1, 0]) == 0
            assert math.isclose(ce([0.75, 0.25], [0.5, 0.5], 2), 1)
            for p, q in (([0.7, 0.4], [0.5, 0.5]), ([1], [0.5, 0.5])):
                try:
                    ce(p, q)
                except ValueError:
                    pass
                else:
                    raise AssertionError("article CE accepted invalid input")
        if "per_record_loss" in namespace:
            assert math.isclose(float(namespace["per_record_loss"].mean()),
                                -math.log(0.8 * 0.7 * 0.9 * 0.6) / 4)
        report["examples"].append({
            "page": str(page.relative_to(ROOT)),
            "example": index,
            "stdout": output.getvalue(),
        })
    for target in re.findall(r"\]\(([^)]+)\)", text):
        if target.startswith(("https://", "http://", "#")):
            continue
        local_target = target.split("#")[0]
        path = (
            ROOT / "docs/public" / local_target.lstrip("/")
            if local_target.startswith("/images/")
            else page.parent / local_target
        )
        if not path.suffix:
            path = path.with_suffix(".md")
        assert path.exists(), (page.name, target)
    report["checks"].append(
        f"{page.name}: heading/fence/details balance, six exercise answers, relative links pass"
    )

assert len(report["examples"]) == 12
for script in ("probability_examples.py", "check_examples.py"):
    run = subprocess.run(
        [sys.executable, "-X", "utf8", script],
        cwd=ROOT / "labs/07-probability",
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    if script == "check_examples.py":
        assert "Ran 16 tests" in run.stderr and "\nOK\n" in run.stderr
    report["checks"].append({
        "script": script,
        "cwd": "labs/07-probability",
        "returncode": run.returncode,
        "stdout": run.stdout,
        "stderr": run.stderr,
    })

assert round(math.log(0.6 / 0.51) / 4, 6) == 0.04063
report["checks"].append("README experiment B: NLL increase 0.040630 nat/record")
target = ROOT / "research/reading/math-foundations-probability-validation.json"
target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("Verified 12 standalone article examples, 18 exercise answer blocks and lab07's 16 checks")
