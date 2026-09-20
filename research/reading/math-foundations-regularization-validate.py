"""Execute authored blocks; independently reconstruct every saved regression row."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import csv
import hashlib
import json
import math
import re
import subprocess
import sys
import warnings
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
page = ROOT / "docs/zh-cn/course/03-math-ml/regularization-and-early-stopping.md"
directory = ROOT / "research/reading/math-foundations-regularization-run-20260919"
metadata = json.loads((directory / "run.json").read_text(encoding="utf-8"))
report = {
    "date": "2026-09-19", "python": sys.version.split()[0], "numpy": np.__version__,
    "article_blocks": [], "checks": [], "history_rows_recomputed": 0,
    "exercise_review": {
        "automated": "six balanced details/summary containers counted; not a proof that answers are correct",
        "manual": "author read all six answers and recalculated arithmetic/early-stop sequence; root separately reviews prose",
    },
    "limitations": [
        "Constructed data, not iid draws or novel-x generalization evidence",
        "No new PDF/article full-reading claims or cloud/GPU computation",
        "Browser, formulas, shared build and chart insertion handled by root",
        "No macOS/Linux shell execution or fresh dependency installation in this batch",
    ],
}
text = page.read_text(encoding="utf-8")
prose = re.sub(r"\x60\x60\x60.*?\x60\x60\x60", "", text, flags=re.S)
assert len(re.findall(r"^# ", prose, re.M)) == 1
assert text.count("<details>") == text.count("</details>") == 6
assert text.count("<summary>查看解答</summary>") == 6
assert len(re.findall(r"^\x60\x60\x60", text, re.M)) % 2 == 0
for target in re.findall(r"\]\(([^)]+)\)", text):
    if target.startswith(("https://", "http://", "#")):
        continue
    path = ROOT / "docs/public" / target.lstrip("/") if target.startswith("/images/") else page.parent / target
    if not path.suffix:
        path = path.with_suffix(".md")
    assert path.exists(), target
blocks = re.findall(r"\x60\x60\x60python\n(.*?)\n\x60\x60\x60", text, re.S)
assert len(blocks) == 3
for i, code in enumerate(blocks, 1):
    namespace = {}
    output = StringIO()
    with warnings.catch_warnings(), redirect_stdout(output):
        warnings.simplefilter("error")
        exec(compile(code, f"{page.name}:block{i}", "exec"), namespace)
    if i == 1:
        assert namespace["X"].shape == (6, 5)
        np.testing.assert_allclose(namespace["X"][3], [.2, .04, .008, .0016, .00032])
    if i == 2:
        assert namespace["data_loss"] == .0625 and namespace["penalty"] == .25
        np.testing.assert_allclose(namespace["gw"], [-.05, -.225])
        assert namespace["gb"] == -.5
    if i == 3:
        assert namespace["best_step"] == 400
        assert namespace["selected"]["degree"] == 5 and namespace["selected"]["lam"] == .01
        assert math.isclose(namespace["test_mse"], metadata["selection"]["test_mse"], abs_tol=1e-13)
        for candidate, saved in zip(namespace["candidates"], metadata["runs"][2:]):
            assert candidate["best"][0] == saved["best"]["step"]
            assert candidate["last"][0] == saved["last"]["step"]
            assert math.isclose(candidate["best_value"], saved["best"]["validation_mse"], abs_tol=1e-13)
    report["article_blocks"].append({"index": i, "stdout": output.getvalue()})
report["checks"].append("3 independent article blocks executed; six answer containers counted and manual review recorded")

tests = subprocess.run([sys.executable, "-X", "utf8", "check_examples.py"],
                       cwd=ROOT / "labs/11-regularization", capture_output=True,
                       text=True, encoding="utf-8", check=True)
assert "Ran 19 tests" in tests.stderr and "\nOK\n" in tests.stderr
report["checks"].append({"lab_checks": tests.stderr})

def close(a, b):
    assert math.isclose(a, b, rel_tol=2e-10, abs_tol=2e-11), (a, b)

def predictions(x_values, weights, bias, center, scale):
    return [
        bias + math.fsum(weight * ((x - center) / scale) ** (j + 1)
                         for j, weight in enumerate(weights))
        for x in x_values
    ]

def mse(predicted, targets):
    return math.fsum((p - y) ** 2 for p, y in zip(predicted, targets)) / len(targets)

assert metadata["environment"]["script_sha256"] == hashlib.sha256(
    (ROOT / "labs/11-regularization/regularization.py").read_bytes()).hexdigest()
train = metadata["data"]["train"]
validation = metadata["data"]["validation"]
for run in metadata["runs"]:
    with (directory / run["history_file"]).open(encoding="utf-8", newline="") as stream:
        raw_rows = list(csv.DictReader(stream))
    assert len(raw_rows) == run["history_rows"]
    previous = None
    best_value, reference, best_step, bad = math.inf, math.inf, None, 0
    rows = []
    for i, raw in enumerate(raw_rows):
        row = {key: (json.loads(value) if key == "w" else
                     int(value) if key in ("step", "best_step", "bad_evaluations") else float(value))
               for key, value in raw.items()}
        rows.append(row)
        assert row["step"] == i
        config, feature = run["config"], run["features"]
        w, b = row["w"], row["b"]
        assert len(w) == config["degree"]
        train_pred = predictions(train["x"], w, b, feature["center"], feature["scale"])
        valid_pred = predictions(validation["x"], w, b, feature["center"], feature["scale"])
        train_loss, valid_loss = mse(train_pred, train["y"]), mse(valid_pred, validation["y"])
        penalty = config["l2"] * math.fsum(v * v for v in w) / 2
        close(row["train_mse"], train_loss)
        close(row["validation_mse"], valid_loss)
        close(row["penalty"], penalty)
        close(row["objective"], train_loss + penalty)
        close(row["weight_norm"], math.sqrt(math.fsum(v * v for v in w)))
        if previous is not None:
            pw, pb = previous["w"], previous["b"]
            pred = predictions(train["x"], pw, pb, feature["center"], feature["scale"])
            residual = [p - y for p, y in zip(pred, train["y"])]
            for j in range(config["degree"]):
                gradient = 2 * math.fsum(
                    ((x - feature["center"]) / feature["scale"]) ** (j + 1) * error
                    for x, error in zip(train["x"], residual)) / len(residual) + config["l2"] * pw[j]
                close(w[j], pw[j] - config["learning_rate"] * gradient)
            close(b, pb - config["learning_rate"] * 2 * math.fsum(residual) / len(residual))
        value = row["validation_mse"]
        if value < best_value:
            best_value, best_step = value, i
        if math.isinf(reference) or value < reference - config["min_delta"]:
            reference, bad = value, 0
        else:
            bad += 1
        assert row["best_step"] == best_step
        assert row["patience_reference"] == reference
        assert row["bad_evaluations"] == bad
        previous = row
    assert rows[run["best"]["step"]] == run["best"]
    assert rows[-1] == run["last"]
    assert run["restored"]["w"] == run["best"]["w"]
    assert run["restored"]["b"] == run["best"]["b"]
    if run["config"]["patience"] is None:
        assert rows[-1]["step"] == run["config"]["max_steps"]
    else:
        assert rows[-1]["bad_evaluations"] == run["config"]["patience"]
    report["history_rows_recomputed"] += len(rows)
    report["checks"].append({
        "history": run["history_file"], "rows": len(rows),
        "verified": "every prediction/loss/penalty/gradient transition/patience/best-last-restored value",
    })
assert report["history_rows_recomputed"] == 7538
candidates = [run for run in metadata["runs"] if run["config"]["patience"] is not None]
winner = min(candidates, key=lambda run: run["best"]["validation_mse"])
assert winner["config"]["name"] == metadata["selection"]["selected_name"]
assert winner["best"]["step"] == metadata["selection"]["selected_step"]
test = metadata["data"]["test"]
test_prediction = predictions(test["x"], winner["restored"]["w"], winner["restored"]["b"],
                              winner["features"]["center"], winner["features"]["scale"])
close(mse(test_prediction, test["y"]), metadata["selection"]["test_mse"])
report["checks"].append("Final candidate/step chosen from validation only; saved test MSE independently recomputed")
report["run_json_sha256"] = hashlib.sha256((directory / "run.json").read_bytes()).hexdigest()
target = ROOT / "research/reading/math-foundations-regularization-validation.json"
target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("Verified 3 independent article blocks, 19 lab checks and 7538 saved training rows.")
print("Counted 6 answer containers; answer correctness was manually reviewed, not proven by the container count.")

