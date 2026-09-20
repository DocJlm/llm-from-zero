"""Small CPU training diagnostics and explicitly scoped optional device checks."""

from __future__ import annotations

import argparse
import contextlib
import copy
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import platform
import statistics
import time
import warnings

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

CLASS_NAMES = ["概念", "数学", "代码"]
KEYWORDS = [("什么", "解释", "含义"), ("计算", "概率", "矩阵"), ("代码", "python", "报错")]
RECORDS = [
    ["t1", "解释 token 的含义", 0], ["t2", "什么是训练", 0],
    ["t3", "解释矩阵的含义", 0], ["t4", "计算两个概率的和", 1],
    ["t5", "计算矩阵乘积", 1], ["t6", "请计算结果并解释步骤", 1],
    ["t7", "给我 Python 代码", 2], ["t8", "这段代码报错了", 2],
    ["t9", "用代码计算概率", 2],
]
CONFIG = {"seed": 29, "hidden": 8, "lr": .2, "steps": 250,
          "zero_lr_steps": 10, "shuffle_seed": 811, "lookup_lr": 1.,
          "lookup_steps": 150, "dtype": "float64", "device": "cpu"}


def configure():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.set_float32_matmul_precision("highest")


def feature_rows(records=RECORDS):
    return [[sum(word in text.lower() for word in group) for group in KEYWORDS]
            for _, text, _ in records]


def data(dtype=torch.float64):
    return torch.tensor(feature_rows(), dtype=dtype), torch.tensor([r[2] for r in RECORDS], dtype=torch.long)


class TopicMLP(nn.Module):
    def __init__(self, dtype=torch.float64):
        super().__init__()
        self.hidden = nn.Linear(3, CONFIG["hidden"], dtype=dtype)
        self.output = nn.Linear(CONFIG["hidden"], 3, dtype=dtype)
        self.register_buffer("feature_scale", torch.ones(3, dtype=dtype))

    def forward(self, x, detach_hidden=False):
        h = torch.relu(self.hidden(x / self.feature_scale))
        if detach_hidden:
            h = h.detach()
        return self.output(h)


def make_model(dtype=torch.float64):
    torch.manual_seed(CONFIG["seed"])
    return TopicMLP(dtype)


def parameter_values(model):
    return {name: p.detach().cpu().tolist() for name, p in model.named_parameters()}


def finite(name, tensor):
    if not bool(torch.isfinite(tensor).all()):
        raise FloatingPointError(f"{name} contains NaN or infinity")


def vector_norm(tensors):
    pieces = [t.detach().reshape(-1).to(device="cpu", dtype=torch.float64) for t in tensors if t is not None]
    return torch.linalg.vector_norm(torch.cat(pieces)).item() if pieces else 0.


def gradient_report(model):
    return {name: {"is_none": p.grad is None,
                   "norm": None if p.grad is None else vector_norm([p.grad]),
                   "finite": None if p.grad is None else bool(torch.isfinite(p.grad).all())}
            for name, p in model.named_parameters()}


def evaluate(model, x, y):
    with torch.no_grad():
        logits = model(x)
        return {"loss": F.cross_entropy(logits, y).item(),
                "accuracy": (logits.argmax(1) == y).double().mean().item(),
                "logits": logits.tolist()}


def fit_fixed_batch(model, x, y, lr, steps):
    optimizer = torch.optim.SGD(model.parameters(), lr=lr, foreach=False)
    initial = parameter_values(model)
    initial_metrics = evaluate(model, x, y)
    history = []
    for step in range(1, steps+1):
        before = {n: p.detach().clone() for n, p in model.named_parameters()}
        optimizer.zero_grad(set_to_none=True)
        finite("inputs", x)
        logits = model(x)
        finite("logits", logits)
        loss = F.cross_entropy(logits, y)
        finite("loss", loss)
        loss.backward()
        gradients = {}
        for name, parameter in model.named_parameters():
            if parameter.grad is None:
                raise RuntimeError(f"missing gradient: {name}")
            finite(name+" gradient", parameter.grad)
            gradients[name] = parameter.grad.tolist()
        grad_norm = vector_norm([p.grad for p in model.parameters()])
        optimizer.step()
        changes = [p.detach()-before[n] for n, p in model.named_parameters()]
        metrics = evaluate(model, x, y)
        history.append({"step": step, "loss_before": loss.item(),
                        "loss_after": metrics["loss"], "accuracy_after": metrics["accuracy"],
                        "gradient_norm": grad_norm, "update_norm": vector_norm(changes),
                        "before": {k: v.tolist() for k, v in before.items()},
                        "gradients": gradients, "after": parameter_values(model)})
    return {"lr": lr, "steps": steps, "x": x.tolist(), "y": y.tolist(),
            "initial_parameters": initial, "initial_metrics": initial_metrics,
            "history": history, "final_metrics": evaluate(model, x, y)}


def conflict_summary(x, y):
    groups = {}
    for row, label in zip(x.tolist(), y.tolist()):
        groups.setdefault(tuple(row), []).append(label)
    total_correct = sum(max(labels.count(k) for k in range(3)) for labels in groups.values())
    loss_floor = 0.
    for labels in groups.values():
        counts = [labels.count(k) for k in range(3)]
        loss_floor -= sum(count*math.log(count/len(labels)) for count in counts if count)
    return {"deterministic_accuracy_upper_bound": total_correct/len(y),
            "unrestricted_distribution_ce_lower_bound": loss_floor/len(y),
            "conflicting_groups": [{"features": list(key), "labels": values}
                                   for key, values in groups.items() if len(set(values)) > 1]}


def disconnect_probes():
    x, y = data()
    model = make_model()
    loss = F.cross_entropy(model(x, detach_hidden=True), y)
    loss.backward()
    detached_hidden = gradient_report(model)
    logits = make_model()(x).detach()
    detached_loss = F.cross_entropy(logits, y)
    try:
        detached_loss.backward()
    except RuntimeError as exc:
        detached_error = str(exc)
    else:
        raise AssertionError("detached scalar unexpectedly supports backward")

    model = make_model()
    unrelated = make_model()
    wrong_optimizer = torch.optim.SGD(unrelated.parameters(), lr=.2)
    before = parameter_values(model)
    wrong_optimizer.zero_grad(set_to_none=True)
    F.cross_entropy(model(x), y).backward()
    grad_norm = vector_norm([p.grad for p in model.parameters()])
    wrong_optimizer.step()
    return {"detached_hidden_gradients": detached_hidden,
            "detached_loss_requires_grad": detached_loss.requires_grad,
            "detached_backward_error": detached_error,
            "wrong_optimizer": {"gradient_norm": grad_norm,
                                "parameters_changed": before != parameter_values(model),
                                "optimizer_parameter_ids_match":
                                {id(p) for p in model.parameters()} ==
                                {id(p) for g in wrong_optimizer.param_groups for p in g["params"]}}}


def numerical_probes():
    z = torch.tensor([-1000.], dtype=torch.float64, requires_grad=True)
    naive = -torch.log(torch.sigmoid(z))
    stable = F.binary_cross_entropy_with_logits(z, torch.ones_like(z))
    stable.backward()
    a = torch.tensor(0., dtype=torch.float64, requires_grad=True)
    value = torch.sqrt(a).square()
    value.backward()
    captured = io.StringIO()
    with contextlib.redirect_stderr(captured), warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            with torch.autograd.detect_anomaly():
                b = torch.tensor(0., dtype=torch.float64, requires_grad=True)
                torch.sqrt(b).square().backward()
        except RuntimeError as exc:
            anomaly_error = str(exc)
        else:
            raise AssertionError("expected a non-finite backward diagnostic")
    p = nn.Parameter(torch.tensor([1., 2.], dtype=torch.float64))
    p.grad = torch.tensor([3., 4.], dtype=torch.float64)
    before_clip = p.grad.clone()
    returned_norm = nn.utils.clip_grad_norm_([p], 2., error_if_nonfinite=True, foreach=False)
    return {"unstable_bce": {"logit": -1000., "naive_loss": str(naive.item()),
                              "stable_loss": stable.item(), "stable_gradient": z.grad.tolist()},
            "finite_forward_bad_backward": {"forward": value.item(), "gradient": str(a.grad.item()),
                                             "anomaly_error": anomaly_error,
                                             "warning_categories": [w.category.__name__ for w in caught]},
            "clip": {"gradient_before": before_clip.tolist(), "max_norm": 2.,
                     "returned_preclip_norm": returned_norm.item(),
                     "gradient_after": p.grad.tolist(), "epsilon": 1e-6}}


def choose_device(name):
    if name not in {"cpu", "cuda", "mps", "auto"}:
        raise ValueError("device must be cpu, cuda, mps or auto")
    cuda_ok, mps_ok = torch.cuda.is_available(), torch.backends.mps.is_available()
    if name == "auto":
        name = "cuda" if cuda_ok else "mps" if mps_ok else "cpu"
    if name == "cuda" and not cuda_ok:
        raise RuntimeError("CUDA was requested but is unavailable in this runtime")
    if name == "mps" and not mps_ok:
        raise RuntimeError("MPS was requested but is unavailable in this runtime")
    return torch.device(name)


def synchronize(device):
    if device.type == "cuda":
        torch.cuda.synchronize(device)
    elif device.type == "mps":
        torch.mps.synchronize()


def device_correctness(device):
    # Identical CPU-created float32 values; do not ask different devices to initialize alike.
    cpu = make_model(torch.float32)
    moved = copy.deepcopy(cpu).to(device)
    x_cpu, y_cpu = data(torch.float32)
    x_device, y_device = x_cpu.to(device), y_cpu.to(device)
    cpu_optimizer = torch.optim.SGD(cpu.parameters(), lr=.1, foreach=False)
    device_optimizer = torch.optim.SGD(moved.parameters(), lr=.1, foreach=False)
    initial = parameter_values(cpu)
    cpu_logits, device_logits = cpu(x_cpu), moved(x_device)
    cpu_loss = F.cross_entropy(cpu_logits, y_cpu)
    device_loss = F.cross_entropy(device_logits, y_device)
    cpu_loss.backward()
    device_loss.backward()
    rtol, atol = 1e-5, 1e-6
    torch.testing.assert_close(device_logits.cpu(), cpu_logits, rtol=rtol, atol=atol)
    torch.testing.assert_close(device_loss.cpu(), cpu_loss, rtol=rtol, atol=atol)
    gradients = {}
    for (name, p_cpu), (_, p_device) in zip(cpu.named_parameters(), moved.named_parameters()):
        torch.testing.assert_close(p_device.grad.cpu(), p_cpu.grad, rtol=rtol, atol=atol)
        gradients[name] = {"cpu": p_cpu.grad.tolist(), "target": p_device.grad.cpu().tolist()}
    cpu_optimizer.step()
    device_optimizer.step()
    for p_cpu, p_device in zip(cpu.parameters(), moved.parameters()):
        torch.testing.assert_close(p_device.cpu(), p_cpu, rtol=rtol, atol=atol)
    return {"target": str(device), "dtype": "float32", "rtol": rtol, "atol": atol,
            "initial_parameters": initial, "x": x_cpu.tolist(), "y": y_cpu.tolist(),
            "cpu_logits": cpu_logits.detach().tolist(), "target_logits": device_logits.detach().cpu().tolist(),
            "cpu_loss": cpu_loss.item(), "target_loss": device_loss.item(),
            "gradients": gradients, "lr": .1,
            "cpu_after": parameter_values(cpu), "target_after": parameter_values(moved),
            "buffers": {n: {"device": str(b.device), "dtype": str(b.dtype)} for n, b in moved.named_buffers()},
            "passed": True}


def timed_forward(device, iterations=100, repeats=5, warmup=10):
    for name, value in [("iterations", iterations), ("repeats", repeats), ("warmup", warmup)]:
        if type(value) is not int or value < (0 if name == "warmup" else 1):
            raise ValueError(f"invalid {name}")
    model = make_model(torch.float32).to(device).eval()
    x, _ = data(torch.float32)
    x = x.repeat(32, 1).to(device)  # 288 x 3; already resident before timed region.
    durations = []
    with torch.no_grad():
        for _ in range(warmup):
            result = model(x)
        synchronize(device)
        for _ in range(repeats):
            synchronize(device)
            start = time.perf_counter()
            for _ in range(iterations):
                result = model(x)
            synchronize(device)
            durations.append(time.perf_counter()-start)
    # MPS does not support float64: transfer after timing, then promote on CPU.
    checksum = result.cpu().double().sum().item()
    seconds_per_forward = [seconds/iterations for seconds in durations]
    return {"device": str(device), "dtype": "float32", "batch_shape": list(x.shape),
            "iterations": iterations, "repeats": repeats, "warmup": warmup,
            "seconds_per_repeat": durations, "seconds_per_forward": seconds_per_forward,
            "median_seconds_per_forward": statistics.median(seconds_per_forward),
            "output_checksum": checksum, "model_parameters": parameter_values(model),
            "scope": "resident input; model forward plus Python dispatch/allocation; no transfer, backward, optimizer, or file I/O"}


def run(device_name="cpu"):
    configure()
    device = choose_device(device_name)
    x, y = data()
    good = fit_fixed_batch(make_model(), x, y, CONFIG["lr"], CONFIG["steps"])
    zero = fit_fixed_batch(make_model(), x, y, 0., CONFIG["zero_lr_steps"])
    permutation = torch.randperm(len(y), generator=torch.Generator().manual_seed(CONFIG["shuffle_seed"]))
    shuffled_y = y[permutation]
    shuffled = fit_fixed_batch(make_model(), x, shuffled_y, CONFIG["lr"], CONFIG["steps"])
    lookup = nn.Linear(len(y), 3, dtype=torch.float64)
    with torch.no_grad():
        lookup.weight.zero_()
        lookup.bias.zero_()
    memorized = fit_fixed_batch(lookup, torch.eye(len(y), dtype=torch.float64), shuffled_y,
                               CONFIG["lookup_lr"], CONFIG["lookup_steps"])
    availability = {"cuda": {"available": torch.cuda.is_available(), "build": torch.version.cuda},
                    "mps": {"available": torch.backends.mps.is_available(), "built": torch.backends.mps.is_built()}}
    report = {"metadata": {"python": platform.python_version(), "torch": str(torch.__version__),
                            "numpy": np.__version__, "threads": torch.get_num_threads(),
                            "float32_matmul_precision": torch.get_float32_matmul_precision(),
                            "cuda_matmul_allow_tf32": bool(torch.backends.cuda.matmul.allow_tf32),
                            "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
              "config": CONFIG, "records": RECORDS, "keywords": KEYWORDS, "class_names": CLASS_NAMES,
              "good": good, "zero_lr": zero, "shuffled_features": shuffled,
              "label_permutation": permutation.tolist(), "shuffled_conflicts": conflict_summary(x, shuffled_y),
              "id_memorization": memorized, "disconnects": disconnect_probes(),
              "numerical": numerical_probes(), "backend_availability": availability,
              "device_correctness": device_correctness(device), "timing": timed_forward(device)}
    return report


def save_output(directory, report):
    directory.mkdir(parents=True, exist_ok=False)
    with (directory/"report.json").open("x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")
    with (directory/"history.csv").open("x", encoding="utf-8", newline="") as handle:
        fields = ["condition", "step", "loss_before", "loss_after", "accuracy_after", "gradient_norm", "update_norm"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for name in ["good", "zero_lr", "shuffled_features", "id_memorization"]:
            for row in report[name]["history"]:
                writer.writerow({"condition": name, **{k: row[k] for k in fields if k != "condition"}})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=["cpu", "cuda", "mps", "auto"], default="cpu")
    parser.add_argument("--output", type=Path, help="new directory; default writes nothing")
    args = parser.parse_args()
    if args.output is not None and args.output.exists():
        parser.error("output directory already exists; choose a new path")
    report = run(args.device)
    if args.output is not None:
        save_output(args.output, report)
    summary = {name: {k: report[name]["final_metrics"][k] for k in ["loss", "accuracy"]}
               for name in ["good", "zero_lr", "shuffled_features", "id_memorization"]}
    summary["device_check"] = report["device_correctness"]["target"]
    summary["median_forward_microseconds"] = report["timing"]["median_seconds_per_forward"]*1e6
    print(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
