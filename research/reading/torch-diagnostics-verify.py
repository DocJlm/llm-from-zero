"""Independent NumPy replay, article execution and CLI checks for Lab 17."""

import contextlib
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs/17-training-diagnostics"
SAVED = ROOT / "research/reading/torch-diagnostics-run-20260919-checksum-cpu"
PAGES = ["debugging-a-training-loop.md", "cpu-to-gpu.md"]


def close(a, b, message, tol=2e-11):
    np.testing.assert_allclose(a, b, rtol=tol, atol=tol, err_msg=message)


def compute(parameters, x, y):
    p = {k: np.array(v, dtype=np.float64) for k, v in parameters.items()}
    mlp = "hidden.weight" in p
    if mlp:
        z = x @ p["hidden.weight"].T + p["hidden.bias"]
        hidden = np.maximum(z, 0)
        logits = hidden @ p["output.weight"].T + p["output.bias"]
    else:
        logits = x @ p["weight"].T + p["bias"]
    shifted = logits-logits.max(1, keepdims=True)
    exp = np.exp(shifted)
    probs = exp/exp.sum(1, keepdims=True)
    loss = (np.log(exp.sum(1))-shifted[np.arange(len(y)), y]).mean()
    dl = probs.copy()
    dl[np.arange(len(y)), y] -= 1
    dl /= len(y)
    if mlp:
        dh = (dl @ p["output.weight"])*(z > 0)
        grads = {"hidden.weight": dh.T @ x, "hidden.bias": dh.sum(0),
                 "output.weight": dl.T @ hidden, "output.bias": dl.sum(0)}
    else:
        grads = {"weight": dl.T @ x, "bias": dl.sum(0)}
    return logits, float(loss), float((logits.argmax(1) == y).mean()), grads


def verify_saved():
    r = json.loads((SAVED/"report.json").read_text(encoding="utf-8"))
    assert r["metadata"]["script_sha256"] == hashlib.sha256((LAB/"training_diagnostics.py").read_bytes()).hexdigest()
    count = 0
    for condition in ["good", "zero_lr", "shuffled_features", "id_memorization"]:
        run = r[condition]
        x, y = np.array(run["x"]), np.array(run["y"], dtype=int)
        previous = run["initial_parameters"]
        _, first_loss, first_accuracy, _ = compute(previous, x, y)
        close(run["initial_metrics"]["loss"], first_loss, condition+" initial loss")
        close(run["initial_metrics"]["accuracy"], first_accuracy, condition+" initial accuracy")
        assert len(run["history"]) == run["steps"]
        for row in run["history"]:
            count += 1
            assert previous == row["before"]
            _, loss, _, grads = compute(row["before"], x, y)
            close(row["loss_before"], loss, condition+" before loss")
            gradient_elements, changes = [], []
            for name, values in row["before"].items():
                close(row["gradients"][name], grads[name], condition+" gradient "+name)
                expected = np.array(values)-run["lr"]*grads[name]
                close(row["after"][name], expected, condition+" SGD "+name)
                gradient_elements.extend(grads[name].ravel())
                changes.extend((np.array(row["after"][name])-values).ravel())
            close(row["gradient_norm"], np.linalg.norm(gradient_elements), "gradient norm")
            close(row["update_norm"], np.linalg.norm(changes), "update norm")
            logits, loss_after, accuracy, _ = compute(row["after"], x, y)
            close(row["loss_after"], loss_after, "after loss")
            close(row["accuracy_after"], accuracy, "after accuracy")
            previous = row["after"]
        close(run["final_metrics"]["logits"], logits, "final logits")
        close(run["final_metrics"]["loss"], loss_after, "final loss")
        close(run["final_metrics"]["accuracy"], accuracy, "final accuracy")

    close(r["shuffled_conflicts"]["deterministic_accuracy_upper_bound"], 7/9, "conflicting accuracy")
    close(r["shuffled_conflicts"]["unrestricted_distribution_ce_lower_bound"], 4*math.log(2)/9, "conflicting loss floor")
    labels = np.array(r["good"]["y"])
    assert r["shuffled_features"]["y"] == labels[r["label_permutation"]].tolist()
    assert r["id_memorization"]["y"] == r["shuffled_features"]["y"]
    close(r["id_memorization"]["x"], np.eye(9), "ID features")

    device = r["device_correctness"]
    logits, loss, _, grads = compute(device["initial_parameters"], np.array(device["x"]), np.array(device["y"]))
    close(device["cpu_logits"], logits, "float32 CPU forward", 1e-6)
    close(device["cpu_loss"], loss, "float32 CPU loss", 1e-6)
    close(device["target_logits"], logits, "target forward", 1e-5)
    for name, gradient in grads.items():
        close(device["gradients"][name]["cpu"], gradient, "float32 CPU gradient", 1e-6)
        close(device["gradients"][name]["target"], gradient, "target gradient", 1e-5)
        expected = np.array(device["initial_parameters"][name])-.1*gradient
        close(device["cpu_after"][name], expected, "float32 CPU update", 1e-6)
        close(device["target_after"][name], expected, "target update", 1e-5)

    timing = r["timing"]
    assert len(timing["seconds_per_repeat"]) == timing["repeats"] == 5
    assert all(t > 0 for t in timing["seconds_per_repeat"])
    per_forward = [t/timing["iterations"] for t in timing["seconds_per_repeat"]]
    close(timing["seconds_per_forward"], per_forward, "per-forward normalization")
    close(timing["median_seconds_per_forward"], statistics.median(per_forward), "timing median")
    tx = np.tile(np.array(r["good"]["x"]), (32,1))
    ty = np.tile(np.array(r["good"]["y"]), 32)
    outputs, _, _, _ = compute(timing["model_parameters"], tx, ty)
    close(timing["output_checksum"], outputs.sum(), "timing computed real outputs", 2e-6)
    with (SAVED/"history.csv").open(encoding="utf-8", newline="") as handle:
        csv_rows = list(csv.DictReader(handle))
    assert len(csv_rows) == count == 660
    for row in csv_rows:
        original = r[row["condition"]]["history"][int(row["step"])-1]
        for key in ["loss_before", "loss_after", "accuracy_after", "gradient_norm", "update_norm"]:
            close(float(row[key]), original[key], "CSV "+key)
    return {"recomputed_updates": count, "csv_rows": len(csv_rows),
            "device_target_actually_checked": device["target"], "timing_repetitions": 5,
            "backend_availability": r["backend_availability"]}


def verify_articles():
    results = []
    for filename in PAGES:
        path = ROOT/"docs/zh-cn/course/04-neural-networks"/filename
        text = path.read_text(encoding="utf-8")
        code_blocks = re.findall(r"```python\n(.*?)\n```", text, re.S)
        for index, block in enumerate(code_blocks, 1):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                exec(compile(block, filename+f"#{index}", "exec"), {"__name__": "__main__"})
            results.append({"page": filename, "block": index, "stdout": output.getvalue()})
        assert text.count("<details>") == text.count("</details>") == 6
        prose = re.sub(r"```.*?```", "", text, flags=re.S)
        assert len(re.findall(r"^# ", prose, re.M)) == 1
        for link in re.findall(r"\]\(([^)]+)\)", prose):
            if link.startswith(("http", "#")):
                continue
            target = path.parent/link.split("#")[0]
            assert target.exists() or target.with_suffix(".md").exists(), link
    return results


def main():
    arithmetic = verify_saved()
    behavior = subprocess.run([sys.executable, "-X", "utf8", str(LAB/"check_examples.py")],
                              check=True, capture_output=True, text=True, encoding="utf-8")
    articles = verify_articles()
    with tempfile.TemporaryDirectory() as temporary:
        result = subprocess.run([sys.executable, "-X", "utf8", str(LAB/"training_diagnostics.py"), "--device", "cpu"],
                                check=True, capture_output=True, text=True, encoding="utf-8", cwd=temporary)
        summary = json.loads(result.stdout)
        assert summary["device_check"] == "cpu"
        assert list(Path(temporary).iterdir()) == []
    report = {"saved_run": str(SAVED.relative_to(ROOT)),
              "independent_numpy_replay": arithmetic, "behavior_checks": behavior.stdout,
              "article_python_blocks": articles, "default_cli_creates_no_output_files": True,
              "exercise_review": "12 answer containers checked structurally; answer arithmetic and meaning separately reviewed manually"}
    (ROOT/"research/reading/torch-diagnostics-mps-fix-validation.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({"recomputed_updates": arithmetic["recomputed_updates"],
                      "standalone_python_blocks": len(articles), "behavior_checks": 19}, ensure_ascii=False))


if __name__ == "__main__":
    main()
