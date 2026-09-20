"""Run independent chapter examples and recompute the saved Lab 15 arithmetic."""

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
SAVED = ROOT / "research/reading/torch-optimization-run-20260919"
PAGES = [
    ("data-and-batches.md", "course-data-and-batches", 407, 5),
    ("loss-input-contracts.md", "course-loss-input-contracts", 408, 5),
    ("optimizers-and-learning-rate.md", "course-optimizers-learning-rate", 409, 4),
]


def close(actual, expected, label):
    if not math.isclose(actual, expected, rel_tol=1e-11, abs_tol=1e-11):
        raise AssertionError(f"{label}: {actual} != {expected}")


def vector_close(actual, expected, label):
    assert len(actual) == len(expected), label
    for index, (a, b) in enumerate(zip(actual, expected)):
        if isinstance(b, (list, tuple)):
            vector_close(a, b, f"{label}[{index}]")
        else:
            close(a, b, f"{label}[{index}]")


def probabilities(logits):
    maximum = max(logits)
    exp = [math.exp(value - maximum) for value in logits]
    total = math.fsum(exp)
    return [value / total for value in exp]


def verify_saved(report):
    # Ordinary Python scalar math; do not call the lab's implementation.
    script = ROOT / "labs/15-batches-loss-optimization/batches_loss_optimization.py"
    assert report["metadata"]["script_sha256"] == hashlib.sha256(script.read_bytes()).hexdigest()
    batches = report["batches"]
    records = {row[0]: (row[1], row[2]) for row in batches["data"]}
    assert len(records) == 4 and batches["parameters_updated"] is False
    total_sum, total_count = 0., 0
    for batch in batches["batches"]:
        xs, ys = zip(*(records[key] for key in batch["ids"]))
        vector_close(batch["x"], [[x] for x in xs], "batch x")
        vector_close(batch["y"], [[y] for y in ys], "batch y")
        count = len(xs)
        squared_sum = math.fsum((2*x-y)**2 for x, y in zip(xs, ys))
        assert batch["shape"] == [count, 1] and batch["count"] == count
        close(batch["squared_error_sum"], squared_sum, "batch sum")
        close(batch["mean"], squared_sum / count, "batch mean")
        total_sum += squared_sum
        total_count += count
    close(batches["weighted_mean"], total_sum / total_count, "weighted evaluation")
    close(batches["wrong_mean_of_batch_means"],
          math.fsum(b["mean"] for b in batches["batches"]) / 2, "wrong evaluation")
    for epoch in batches["shuffled_epochs"]:
        assert sorted(key for batch in epoch for key in batch) == sorted(records)
    assert batches["drop_last_ids"] == [["t1", "t2", "t3"]]

    losses = report["losses"]
    p = [probabilities(row) for row in losses["logits"]]
    vector_close(losses["probabilities"], p, "CE p")
    labels = losses["index_targets"]
    hard = [-math.log(row[target]) for row, target in zip(p, labels)]
    hard_grad = [[(value - (column == target)) / 2
                  for column, value in enumerate(row)] for row, target in zip(p, labels)]
    vector_close(losses["ce_index"]["per_item"], hard, "hard per item")
    close(losses["ce_index"]["mean"], math.fsum(hard)/2, "hard mean")
    vector_close(losses["ce_index"]["gradient"], hard_grad, "hard gradient")
    targets = losses["ce_soft"]["targets"]
    soft_sum = -math.fsum(t*math.log(prob) for row, ps in zip(targets, p)
                          for t, prob in zip(row, ps))
    close(losses["ce_soft"]["mean"], soft_sum/2, "soft mean")
    vector_close(losses["ce_soft"]["gradient"],
                 [[(prob-t)/2 for prob, t in zip(ps, ts)] for ps, ts in zip(p, targets)],
                 "soft gradient")
    second_p = [probabilities(row) for row in p]
    close(losses["wrong_softmax_then_ce"],
          -math.fsum(math.log(row[target]) for row, target in zip(second_p, labels))/2,
          "wrong softmax then CE")
    weights = losses["weighted_ce"]["weights"]
    denominator = math.fsum(weights[target] for target in labels)
    numerator = math.fsum(value*weights[target] for value, target in zip(hard, labels))
    weighted = losses["weighted_ce"]
    close(weighted["index_denominator"], denominator, "index weighted denominator")
    close(weighted["index_sum"], numerator, "weighted sum")
    close(weighted["index_mean"], numerator/denominator, "weighted mean")
    close(weighted["soft_mean"],
          -math.fsum(t*w*math.log(prob) for ts, ps in zip(targets, p)
                     for t, w, prob in zip(ts, weights, ps))/2, "soft weighted mean")
    assert weighted["soft_denominator"] == 2
    ignored = losses["ce_ignore"]
    assert ignored["valid_count"] == 2 and ignored["targets"] == [0, 2, -100]
    close(ignored["mean"], math.fsum(hard)/2, "ignore mean")
    vector_close(ignored["gradient"], hard_grad + [[0., 0., 0.]], "ignore gradient")

    bce = losses["bce_extreme"]
    per = [max(z, 0)-z*y+math.log1p(math.exp(-abs(z)))
           for z, y in zip(bce["logits"], bce["targets"])]
    sigmoid = [1/(1+math.exp(-z)) if z >= 0 else math.exp(z)/(1+math.exp(z))
               for z in bce["logits"]]
    vector_close(bce["per_element"], per, "BCE per element")
    close(bce["mean"], math.fsum(per)/len(per), "BCE mean")
    vector_close(bce["gradient"], [(s-y)/len(per) for s, y in zip(sigmoid, bce["targets"])],
                 "BCE gradient")
    mask = losses["bce_mask"]
    valid_count = sum(sum(row) for row in mask["mask"])
    assert mask["valid_count"] == valid_count == 3
    close(mask["mean"], math.log(2), "BCE mask mean")
    close(mask["wrong_zero_then_mean"], 3*math.log(2)/4, "BCE wrong mask mean")
    vector_close(mask["gradient"],
                 [[(.5-y)/valid_count if valid else 0. for y, valid in zip(ys, ms)]
                  for ys, ms in zip(mask["targets"], mask["mask"])], "BCE mask gradient")
    token = losses["token_layout"]
    sequence_losses = [
        [-math.log(probabilities(z)[target]) for z, target in zip(zs, ys) if target != -100]
        for zs, ys in zip(token["logits"], token["targets"])
    ]
    assert token["valid_count"] == sum(len(row) for row in sequence_losses) == 3
    close(token["mean"], math.fsum(math.fsum(row) for row in sequence_losses)/3, "token mean")
    close(token["mean_of_sequence_means"],
          math.fsum(math.fsum(row)/len(row) for row in sequence_losses)/2, "sequence mean")

    # Four supplied-gradient probes plus the two fresh-state decay probes.
    rows_checked = 0
    for probe in report["optimizers"] + report["decay"]:
        parameter, m, v, momentum = probe["initial"], 0., 0., 0.
        for step, row in enumerate(probe["history"], start=1):
            close(row["before"], parameter, "optimizer before")
            assert row["step"] == step
            gradient = row["supplied_gradient"]
            if probe["name"] in ("sgd", "momentum"):
                gradient += probe["decay"] * parameter
                momentum = probe["momentum"] * momentum + gradient
                parameter -= probe["lr"] * momentum
                if probe["name"] == "momentum":
                    close(row["state"]["momentum_buffer"], momentum, "momentum state")
            else:
                if probe["name"] == "adam":
                    gradient += probe["decay"] * parameter
                else:
                    parameter *= 1 - probe["lr"] * probe["decay"]
                beta1, beta2 = probe["betas"]
                m = beta1*m + (1-beta1)*gradient
                v = beta2*v + (1-beta2)*gradient**2
                corrected_m, corrected_v = m/(1-beta1**step), v/(1-beta2**step)
                parameter -= probe["lr"] * corrected_m / (math.sqrt(corrected_v)+probe["eps"])
                close(row["state"]["exp_avg"], m, "Adam first moment")
                close(row["state"]["exp_avg_sq"], v, "Adam raw second moment")
                close(row["state"]["step"], step, "Adam step")
            close(row["after"], parameter, "optimizer after")
            rows_checked += 1
    with (SAVED / "optimizer-probes.csv").open(encoding="utf-8", newline="") as stream:
        csv_rows = list(csv.DictReader(stream))
    flattened = [(probe["name"], row) for probe in report["optimizers"] for row in probe["history"]]
    assert len(csv_rows) == len(flattened) == 12
    for csv_row, (name, row) in zip(csv_rows, flattened):
        assert csv_row["name"] == name
        for key in ("step", "supplied_gradient", "before", "after"):
            close(float(csv_row[key]), row[key], "CSV " + key)

    data = list(records.values())
    def gradients(w, b, rows):
        n = len(rows)
        return [math.fsum(2*(w*x+b-y)*x for x, y in rows)/n,
                math.fsum(2*(w*x+b-y) for x, y in rows)/n]
    for observed in report["accumulation"]:
        mode = observed["mode"]
        w, b = 0., 0.
        if mode in ("large", "weighted"):
            grad = gradients(w, b, data)
            w, b = w-.05*grad[0], b-.05*grad[1]
            expected_steps = 1
        elif mode == "wrong_equal":
            left, right = gradients(w, b, data[:3]), gradients(w, b, data[3:])
            grad = [(a+b)/2 for a, b in zip(left, right)]
            w, b = w-.05*grad[0], b-.05*grad[1]
            expected_steps = 1
        elif mode == "separate_updates":
            for part in (data[:3], data[3:]):
                grad = gradients(w, b, part)
                w, b = w-.05*grad[0], b-.05*grad[1]
            expected_steps = 2
        else:
            raise AssertionError(mode)
        vector_close(observed["last_or_accumulated_gradient"], grad, "accumulation gradient")
        close(observed["weight"], w, "accumulation w")
        close(observed["bias"], b, "accumulation b")
        close(observed["loss"], math.fsum((w*x+b-y)**2 for x, y in data)/len(data),
              "accumulation MSE")
        assert observed["optimizer_steps"] == expected_steps
    parameter = 1.
    for index, row in enumerate(report["scheduler"]["history"]):
        used = .1 * .5**(index//2)
        next_rate = .1 * .5**((index+1)//2)
        close(row["before"], parameter, "scheduler before")
        parameter -= used
        close(row["after"], parameter, "scheduler after")
        close(row["lr_used"], used, "scheduler used rate")
        close(row["lr_next"], next_rate, "scheduler next rate")
    return {"supplied_gradient_rows_recomputed": rows_checked, "csv_rows_verified": 12,
            "batch_groups_verified": 2, "loss_cases_verified": 9,
            "regression_arrangements_recomputed": 4, "scheduler_steps_recomputed": 5}


def verify_blocks(report):
    records, answer_count = [], 0
    all_ids = set()
    for path in (ROOT / "docs/zh-cn").rglob("*.md"):
        match = re.search(r"^id:\s*(\S+)\s*$", path.read_text(encoding="utf-8"), re.MULTILINE)
        if match:
            all_ids.add(match.group(1))
    for filename, page_id, order, count in PAGES:
        path = DOC / filename
        text = path.read_text(encoding="utf-8")
        assert f"id: {page_id}\n" in text and f"order: {order}\n" in text
        assert len(re.findall(r"^# ", text, re.MULTILINE)) == 1
        assert text.count("<details>") == text.count("</details>")
        answers = text.count("<summary>展开解答</summary>")
        assert answers == 6
        answer_count += answers
        related = re.search(r"^related:\n(.*?)(?=^\S)", text, re.MULTILINE | re.DOTALL)
        if related:
            for ref in re.findall(r"^\s+-\s+(\S+)", related.group(1), re.MULTILINE):
                assert ref in all_ids, f"missing related id {ref}"
        prerequisite = re.search(r"^\s+link:\s+(\S+)", text, re.MULTILINE).group(1)
        assert (path.parent / (prerequisite+".md")).resolve().exists()
        for link in re.findall(r"\]\(((?:\./|\.\./)[^)]+)\)", text):
            candidate = (path.parent / link.split("#")[0]).resolve()
            if not candidate.suffix:
                candidate = candidate.with_suffix(".md")
            assert candidate.exists(), f"missing local link {link}"
        blocks = re.findall(r"^```python\n(.*?)^```\s*$", text, re.MULTILINE | re.DOTALL)
        assert len(blocks) == count
        for index, code in enumerate(blocks, start=1):
            # Main guards in chapter 407 must actually run, not just define functions.
            namespace = {"__name__": "__main__"}
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream), warnings.catch_warnings():
                warnings.simplefilter("error")
                exec(compile(code, f"{filename}:block{index}", "exec"), namespace)
            output = stream.getvalue()
            assert output.strip(), "independent example should execute and print observations"
            if order == 407:
                expected = {
                    1: ("样本数： 4", "批数： 2", "(3, 1)", "(1, 1)"),
                    2: ("['t1', 't2', 't3']", "[[1.0], [2.0], [4.0]]", "['t4']"),
                    3: ("[[0, 1, 2], [3]]", "[[0, 2, 1], [3]]"),
                    4: ("正确整体均值： 0.75", "0.8333333333333333"),
                    5: ("这里只示范程序入口保护",),
                }[index]
                assert all(item in output for item in expected)
            elif order == 408:
                if index <= 2:
                    name = "ce_index" if index == 1 else "ce_soft"
                    close(namespace["loss"].item(), report["losses"][name]["mean"], name)
                    vector_close(namespace["logits"].grad.tolist(),
                                 report["losses"][name]["gradient"], name+" chapter gradient")
                elif index == 3:
                    vector_close(namespace["losses"].detach().tolist(),
                                 report["losses"]["bce_extreme"]["per_element"], "chapter BCE")
                elif index == 4:
                    close(namespace["loss"].item(), math.log(2), "chapter mask")
                    vector_close(namespace["logits"].grad.tolist(),
                                 report["losses"]["bce_mask"]["gradient"], "chapter mask gradient")
                else:
                    close(namespace["flat_loss"].item(), report["losses"]["token_layout"]["mean"],
                          "chapter token")
                    close(namespace["axis_loss"].item(), namespace["flat_loss"].item(), "token axes")
                    vector_close(namespace["logits"].grad[1, 0].tolist(), [0., 0., 0.], "ignored token")
            elif index == 1:
                for probe in report["optimizers"]:
                    expected = [round(row["after"], 9) for row in probe["history"]]
                    assert str(expected) in output
            elif index == 2:
                assert "0.90000001" in output and "0.99 0.0 0.0" in output
            elif index == 3:
                close(namespace["parameter"].item(), report["scheduler"]["history"][-1]["after"],
                      "chapter scheduler")
            elif index == 4:
                vector_close(namespace["gradients"], [-70., -49/3], "chapter incorrect accumulation")
                close(namespace["model"].weight.item(), 3.5, "chapter incorrect accumulation w")
            records.append({"page": str(path.relative_to(ROOT)), "block": index,
                            "code_sha256": hashlib.sha256(code.encode()).hexdigest(), "stdout": output})
    return records, answer_count


def main():
    torch.set_num_threads(1)
    report = json.loads((SAVED/"report.json").read_text(encoding="utf-8"))
    saved_checks = verify_saved(report)
    examples, answer_count = verify_blocks(report)
    process = subprocess.run(
        [sys.executable, "-X", "utf8", str(ROOT/"labs/15-batches-loss-optimization/check_examples.py")],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=60, check=True)
    assert "Ran 27 tests" in process.stderr and process.stderr.rstrip().endswith("OK")
    result = {
        "date": "2026-09-19", "python": sys.version.split()[0], "torch": torch.__version__,
        "numpy": np.__version__, "report_path": str(SAVED.relative_to(ROOT)/"report.json"),
        "report_sha256": hashlib.sha256((SAVED/"report.json").read_bytes()).hexdigest(),
        "saved_output_checks": saved_checks, "examples": examples,
        "lab_check_count": 27, "lab_check_output": process.stdout+process.stderr,
        "answer_containers_counted": answer_count,
        "answer_review_scope": (
            "Script checks 18 answer containers only. The author separately read and checked all "
            "18 explanations and arithmetic. Root review is separate; this is not a proof of prose correctness."),
    }
    destination = ROOT/"research/reading/torch-optimization-validation.json"
    destination.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+"\n",
                           encoding="utf-8")
    print(f"Verified {len(examples)} independent Python blocks and 27 lab checks.")
    print("Recomputed 14 supplied-gradient updates, 12 CSV rows, 4 regression arrangements and 5 scheduled updates.")
    print(f"Counted {answer_count} answer containers; prose answers have separate manual review.")


if __name__ == "__main__":
    main()
