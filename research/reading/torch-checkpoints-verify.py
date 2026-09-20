"""Independently recompute Lab 16 using NumPy, then run standalone chapter blocks."""

import contextlib
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs/16-validation-checkpoints"
SAVED = ROOT / "research/reading/torch-checkpoints-run-20260919"
DOC = ROOT / "docs/zh-cn/course/04-neural-networks"


def close(a, b, label):
    np.testing.assert_allclose(a, b, rtol=2e-12, atol=2e-12, err_msg=label)


def replay(history, initial_momentum=None):
    velocity = {} if initial_momentum is None else {k: np.array(v) for k, v in initial_momentum.items()}
    previous = None
    for row in history:
        w = {k: np.array(v) for k, v in row["before"].items()}
        if previous is not None:
            for name in w:
                close(w[name], previous[name], "parameter continuity")
        x, y, scale = [np.array(row[k]) for k in ["x", "y", "dropout_scale"]]
        z = x @ w["hidden.weight"].T + w["hidden.bias"]
        h = np.maximum(z, 0)
        masked = h * scale
        prediction = masked @ w["output.weight"].T + w["output.bias"]
        error = prediction-y
        close(row["prediction"], prediction, "forward prediction")
        close(row["loss"], np.mean(error**2), "MSE")
        assert set(np.unique(scale)) <= {0., 4./3.}
        derivative = 2*error/error.size
        hidden_derivative = (derivative @ w["output.weight"]) * scale * (z > 0)
        grads = {"output.weight": derivative.T @ masked,
                 "output.bias": derivative.sum(0),
                 "hidden.weight": hidden_derivative.T @ x,
                 "hidden.bias": hidden_derivative.sum(0)}
        for name in w:
            close(row["gradients"][name], grads[name], "analytic gradient: " + name)
            velocity[name] = .9*velocity[name] + grads[name] if name in velocity else grads[name]
            close(row["momentum"][name], velocity[name], "momentum: " + name)
            close(row["after"][name], w[name]-row["lr_used"]*velocity[name], "SGD update: " + name)
        previous = row["after"]
        # These rows use eval mode: no Dropout and no state mutation.
        if "validation" in row:
            a = {k: np.array(v) for k, v in row["after"].items()}
            vx, vy = np.array([[.6], [1.2]]), np.array([[.65], [1.25]])
            vp = np.maximum(vx @ a["hidden.weight"].T + a["hidden.bias"], 0)
            vp = vp @ a["output.weight"].T + a["output.bias"]
            close(row["validation"]["prediction"], vp, "validation forward")
            close(row["validation"]["mse"], np.mean((vp-vy)**2), "validation MSE")
    return velocity


def verify_report():
    report = json.loads((SAVED / "report.json").read_text(encoding="utf-8"))
    assert report["metadata"]["script_sha256"] == hashlib.sha256((LAB / "validation_checkpoints.py").read_bytes()).hexdigest()
    assert report["checkpoint"]["sha256"] == hashlib.sha256((SAVED / "checkpoint-step3.pt").read_bytes()).hexdigest()
    full = report["continuous"]
    assert full == report["resumed"] and len(full) == 6
    replay(full)
    for row in full:
        step = row["step"]
        close(row["lr_used"], .02*.5**((step-1)//2), "scheduler used lr")
        close(row["lr_next"], .02*.5**(step//2), "scheduler next lr")
        assert row["scheduler_last_epoch"] == step
        assert row["indices"] == row["permutation"][row["cursor"]-2:row["cursor"]]
        data = report["data"]["training"]
        close(row["x"], [[data[i][1]/5] for i in row["indices"]], "original x")
        close(row["y"], [[data[i][2]/10] for i in row["indices"]], "original y")
    for key, control in report["omitted_state_controls"].items():
        initial = None if key == "optimizer" else full[2]["momentum"]
        replay(control["history"], initial)
        differences = [np.max(np.abs(np.array(control["history"][-1]["after"][k])-np.array(full[-1]["after"][k]))) for k in full[-1]["after"]]
        close(control["max_final_parameter_difference"], max(differences), key)
        assert max(differences) > 0
    bn = report["mode_probes"]["batch_norm"]
    x = np.array(bn["input"])
    close(bn["training_output"], (x-[2, 4])/np.sqrt(np.array([1, 4])+1e-5), "BN forward")
    close(bn["running_mean"], [.5, 1], "running mean")
    close(bn["running_var"], [1.25, 2.75], "running variance")
    close(bn["eval_output"], (x-[.5, 1])/np.sqrt(np.array([1.25, 2.75])+1e-5), "BN eval")
    with (SAVED / "history.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == len(full)
    for csv_row, json_row in zip(rows, full):
        assert int(csv_row["step"]) == json_row["step"] and csv_row["ids"] == " ".join(json_row["ids"])
        close(float(csv_row["loss"]), json_row["loss"], "CSV loss")
        close(float(csv_row["validation_mse"]), json_row["validation"]["mse"], "CSV validation")
    return {"continuous_steps_recomputed": 6, "control_steps_recomputed": 12,
            "csv_rows_checked": 6, "exact_resumed_history_equal": True}


def chapter_blocks():
    results = []
    for filename in ["validation-modes-and-regularization.md", "checkpoints-and-resume.md"]:
        page = DOC / filename
        text = page.read_text(encoding="utf-8")
        blocks = re.findall(r"```python\n(.*?)\n```", text, flags=re.S)
        for number, code in enumerate(blocks, 1):
            capture = io.StringIO()
            with contextlib.redirect_stdout(capture):
                exec(compile(code, f"{filename}#{number}", "exec"), {"__name__": "__main__"})
            results.append({"file": filename, "block": number, "stdout": capture.getvalue()})
        assert text.count("<details>") == 6 and text.count("</details>") == 6
    return results


def main():
    arithmetic = verify_report()
    checked = subprocess.run([sys.executable, "-X", "utf8", str(LAB/"check_examples.py")], check=True, capture_output=True, text=True, encoding="utf-8")
    blocks = chapter_blocks()
    resumed = subprocess.run([sys.executable, "-X", "utf8", str(LAB/"validation_checkpoints.py"), "--resume", str(SAVED/"checkpoint-step3.pt")], check=True, capture_output=True, text=True, encoding="utf-8")
    assert json.loads(resumed.stdout)["resumed_steps"] == [4, 5, 6]
    result = {"report_arithmetic": arithmetic, "behavior_checks": checked.stdout,
              "standalone_python_blocks": blocks, "resume_cli": json.loads(resumed.stdout),
              "exercise_note": "12 answer containers counted by script; correctness is a separate manual mathematical/editorial review, not established by container counting"}
    target = ROOT / "research/reading/torch-checkpoints-validation.json"
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({"arithmetic": arithmetic, "python_blocks": len(blocks), "behavior_checks": 19}, ensure_ascii=False))


if __name__ == "__main__":
    main()
