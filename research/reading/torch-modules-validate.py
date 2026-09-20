"""Execute each chapter block independently; verify saved numerical artifacts."""

from __future__ import annotations

import contextlib
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import warnings

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/zh-cn/course/04-neural-networks"
SAVED = ROOT / "research/reading/torch-modules-run-20260919"
PAGES = [
    ("modules-and-parameters.md", "course-torch-modules-parameters", 404, 4),
    ("activations-and-initialization.md", "course-activations-initialization", 405, 3),
    ("training-step.md", "course-torch-training-step", 406, 3),
]


def close(a, b, label, rel=1e-11, absolute=1e-11):
    if not math.isclose(a, b, rel_tol=rel, abs_tol=absolute):
        raise AssertionError(f"{label}: {a} != {b}")


def verify_saved(report):
    script = ROOT / "labs/13-modules-and-training/modules_training.py"
    assert report["metadata"]["script_sha256"] == hashlib.sha256(script.read_bytes()).hexdigest()
    module = report["modules"]
    params = module["parameters"]
    expected_logits = []
    for x in module["points"]:
        hidden = [
            max(0., sum(a*b for a, b in zip(x, row)) + bias)
            for row, bias in zip(params["hidden.weight"], params["hidden.bias"])
        ]
        expected_logits.append(sum(a*b for a, b in zip(hidden, params["output.weight"][0]))
                               + params["output.bias"][0])
    assert expected_logits == module["logits"] == [-1., 1., 1., -1.]
    assert module["training_performed"] is False
    regression = report["regression"]
    x, y = regression["data"]["x"], regression["data"]["y"]
    w = regression["config"]["initial_weight"]
    b = regression["config"]["initial_bias"]
    rate = regression["config"]["learning_rate"]
    with (SAVED / "regression-history.csv").open(encoding="utf-8", newline="") as stream:
        csv_rows = list(csv.DictReader(stream))
    assert len(csv_rows) == len(regression["history"]) == regression["config"]["steps"] == 100
    for step, (row, csv_row) in enumerate(zip(regression["history"], csv_rows)):
        residuals = [w*xi+b-yi for xi, yi in zip(x, y)]
        loss = math.fsum(r*r for r in residuals) / len(x)
        gw = math.fsum(2*r*xi for r, xi in zip(residuals, x)) / len(x)
        gb = math.fsum(2*r for r in residuals) / len(x)
        assert row["step"] == step
        for key, value in [("weight", w), ("bias", b), ("loss", loss),
                           ("weight_grad", gw), ("bias_grad", gb)]:
            close(row[key], value, f"row {step} {key}")
        w -= rate * gw
        b -= rate * gb
        after = math.fsum((w*xi+b-yi)**2 for xi, yi in zip(x, y)) / len(x)
        for key, value in [("weight_after", w), ("bias_after", b), ("loss_after", after)]:
            close(row[key], value, f"row {step} {key}")
        for key, value in row.items():
            assert float(csv_row[key]) == value
    close(regression["final"]["weight"], w, "final w")
    close(regression["final"]["bias"], b, "final b")
    close(regression["final"]["loss"], after, "final loss")
    assert regression["final"]["gradients_cleared"]
    signal = report["signals"]
    generator = torch.Generator().manual_seed(signal["seed"])
    original = torch.randn(signal["batch"], signal["width"], dtype=torch.float64, generator=generator)
    directions = [
        torch.randn(signal["width"], signal["width"], dtype=torch.float64, generator=generator)
        for _ in range(signal["depth"])
    ]
    for case in signal["cases"]:
        point = original.clone().requires_grad_()
        h = point
        for index in range(signal["depth"] + 1):
            close(h.detach().square().mean().item(), case["layers"][index]["second_moment"],
                  f"signal {case['scale']} layer {index}", absolute=1e-15)
            close(h.detach().mean().item(), case["layers"][index]["mean"], "signal mean", absolute=1e-15)
            if index < signal["depth"]:
                matrix = directions[index] * case["scale"] * math.sqrt(2 / signal["width"])
                h = torch.relu(h @ matrix.T)
        h.mean().backward()
        close(point.grad.square().mean().sqrt().item(), case["input_gradient_rms"],
              "input gradient", absolute=1e-15)
    return {"regression_rows_independently_recomputed": 100,
            "csv_rows_match_report": 100,
            "signal_layer_observations_reconstructed": 21,
            "xor_points_recomputed": 4}


def verify_blocks(report):
    records = []
    answer_containers = 0
    for filename, page_id, order, expected_blocks in PAGES:
        path = DOC / filename
        text = path.read_text(encoding="utf-8")
        assert f"id: {page_id}\n" in text
        assert f"order: {order}\n" in text
        assert len(re.findall(r"^# ", text, re.MULTILINE)) == 1
        assert text.count("<details>") == text.count("</details>")
        answers = text.count("<summary>展开解答</summary>")
        assert answers == 6
        answer_containers += answers
        for link in re.findall(r"\]\(((?:\./|\.\./)[^)]+)\)", text):
            candidate = (path.parent / link.split("#")[0]).resolve()
            if not candidate.suffix:
                candidate = candidate.with_suffix(".md")
            assert candidate.exists(), f"missing local link: {link}"
        prerequisite = re.search(r"^\s+link:\s+(\S+)", text, re.MULTILINE).group(1)
        assert (path.parent / (prerequisite + ".md")).resolve().exists()
        blocks = re.findall(r"^```python\n(.*?)^```\s*$", text, re.MULTILINE | re.DOTALL)
        assert len(blocks) == expected_blocks
        for index, code in enumerate(blocks, start=1):
            namespace = {"__name__": "__chapter_example__"}
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream), warnings.catch_warnings():
                warnings.simplefilter("error")
                exec(compile(code, f"{filename}:block{index}", "exec"), namespace)
            output = stream.getvalue()
            if order == 404 and index == 1:
                assert namespace["y"].detach().tolist() == [[5.5, 4., 0.]]
            elif order == 404 and index == 2:
                assert namespace["logits"].detach().squeeze(1).tolist() == report["modules"]["logits"]
            elif order == 404 and index == 3:
                assert namespace["model"].ordinary.grad.item() == 1.
            elif order == 404 and index == 4:
                assert namespace["model"].scratch.dtype == torch.float64
                assert namespace["model"].center.dtype == torch.float32
            elif order == 405 and index == 1:
                assert "1.083315" in output and "-0.083315" in output
            elif order == 405 and index == 2:
                assert tuple(namespace["layer"].weight.shape) == (3, 4)
                assert namespace["layer"].bias.detach().tolist() == [0., 0., 0.]
            elif order == 405 and index == 3:
                for case in report["signals"]["cases"]:
                    assert str([f"{row['second_moment']:.6g}" for row in case["layers"]]) in output
                    assert f"{case['input_gradient_rms']:.6g}" in output
            elif order == 406 and index == 1:
                assert namespace["loss"].item() == 54.75
                close(namespace["new_loss"].item(), 3.093125, "chapter first step")
            elif order == 406 and index == 2:
                assert tuple(namespace["residual"].shape) == (4, 1)
                close(namespace["residual"].square().mean().item(), 3.093125, "chapter residual")
            elif order == 406 and index == 3:
                assert len(namespace["history"]) == 100
                close(namespace["final_loss"], report["regression"]["final"]["loss"], "chapter final")
            records.append({"page": str(path.relative_to(ROOT)), "block": index,
                            "code_sha256": hashlib.sha256(code.encode()).hexdigest(), "stdout": output})
    return records, answer_containers


def main():
    torch.set_num_threads(1)
    report = json.loads((SAVED / "report.json").read_text(encoding="utf-8"))
    observations = verify_saved(report)
    examples, answers = verify_blocks(report)
    process = subprocess.run(
        [sys.executable, "-X", "utf8", str(ROOT / "labs/13-modules-and-training/check_examples.py")],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=60, check=True)
    assert "Ran 27 tests" in process.stderr and process.stderr.rstrip().endswith("OK")
    result = {
        "date": "2026-09-19", "python": sys.version.split()[0],
        "torch": torch.__version__, "numpy": np.__version__,
        "report_sha256": hashlib.sha256((SAVED / "report.json").read_bytes()).hexdigest(),
        "saved_output_checks": observations, "examples": examples,
        "lab_check_count": 27, "lab_check_output": process.stdout + process.stderr,
        "answer_containers_counted": answers,
        "answer_review_scope": "Container count only. Author manually checked all 18 answers; root independently read and checked them. This script does not prove prose correctness.",
    }
    destination = ROOT / "research/reading/torch-modules-validation.json"
    destination.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                           encoding="utf-8")
    print(f"Verified {len(examples)} independent chapter blocks, 27 lab checks, 100 saved updates and 21 signal observations.")
    print(f"Counted {answers} answer containers; answers have separate manual review.")


if __name__ == "__main__":
    main()
