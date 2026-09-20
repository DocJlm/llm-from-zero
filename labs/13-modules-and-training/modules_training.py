"""Original CPU examples for chapters 404–406; no external data or APIs."""

from __future__ import annotations

import argparse
import csv
import hashlib
import inspect
import json
import math
import platform
from pathlib import Path

import numpy as np
import torch
from torch import nn

DTYPE = torch.float64
SEED = 20260919
POINTS = [[0.0, 0.0], [1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]
TARGETS = [0, 1, 1, 0]
TRAIN_X = [1.0, 2.0, 4.0, 5.0]
TRAIN_Y = [3.0, 5.0, 8.0, 11.0]


class HandXOR(nn.Module):
    """The hand-chosen map from chapter 401, expressed as registered layers."""

    def __init__(self):
        super().__init__()
        self.hidden = nn.Linear(2, 2, dtype=DTYPE, device="cpu")
        self.output = nn.Linear(2, 1, dtype=DTYPE, device="cpu")
        with torch.no_grad():
            # Linear stores [output, input]; these are transposes of chapter 401 W.
            self.hidden.weight.copy_(torch.tensor([[1., -1.], [-1., 1.]], dtype=DTYPE))
            self.hidden.bias.zero_()
            self.output.weight.copy_(torch.tensor([[2., 2.]], dtype=DTYPE))
            self.output.bias.fill_(-1.)

    def forward(self, x):
        return self.output(torch.relu(self.hidden(x)))


class CenteredScore(nn.Module):
    """A training-derived constant is state, but is not a fitted parameter."""

    def __init__(self):
        super().__init__()
        self.weight = nn.Parameter(torch.tensor(2., dtype=DTYPE))
        self.bias = nn.Parameter(torch.tensor(1., dtype=DTYPE))
        self.register_buffer("center", torch.tensor(3., dtype=DTYPE))
        self.scratch = torch.tensor(9., dtype=DTYPE)

    def forward(self, x):
        return (x - self.center) * self.weight + self.bias


def module_observations():
    model = HandXOR()
    x = torch.tensor(POINTS, dtype=DTYPE)
    with torch.no_grad():
        hidden = torch.relu(model.hidden(x))
        logits = model(x)
    registration = CenteredScore()
    values = registration(torch.tensor([2., 4.], dtype=DTYPE)).detach().tolist()
    before_parameters = [name for name, _ in registration.named_parameters()]
    before_buffers = [name for name, _ in registration.named_buffers()]
    registration.float()
    return {
        "points": POINTS,
        "labels": TARGETS,
        "hand_specified": True,
        "training_performed": False,
        "parameters": {name: p.detach().tolist() for name, p in model.named_parameters()},
        "parameter_shapes": {name: list(p.shape) for name, p in model.named_parameters()},
        "total_parameters": sum(p.numel() for p in model.parameters()),
        "trainable_parameters": sum(p.numel() for p in model.parameters() if p.requires_grad),
        "hidden": hidden.tolist(),
        "logits": logits.squeeze(1).tolist(),
        "predictions": (logits.squeeze(1) >= 0).to(torch.int64).tolist(),
        "registration": {
            "parameters": before_parameters,
            "buffers": before_buffers,
            "state_keys": list(registration.state_dict()),
            "centered_outputs_before_cast": values,
            "dtype_after_float": {
                "weight": str(registration.weight.dtype),
                "center": str(registration.center.dtype),
                "scratch": str(registration.scratch.dtype),
            },
        },
    }


def activation_observations():
    results = {}
    values = [-8., -2., -1., 0., 1., 2., 8.]
    for name, fn in [
        ("sigmoid", torch.sigmoid), ("tanh", torch.tanh),
        ("relu", torch.relu), ("gelu_exact", nn.GELU(approximate="none")),
    ]:
        x = torch.tensor(values, dtype=DTYPE, requires_grad=True)
        y = fn(x)
        y.sum().backward()
        results[name] = {"values": y.detach().tolist(), "derivatives": x.grad.tolist()}
    return {"inputs": values, "functions": results, "trained": False}


def symmetry_observations():
    # Both hidden units see x=1, have w=1, b=0 and outgoing coefficient 1.
    first = nn.Linear(1, 2, dtype=DTYPE)
    second = nn.Linear(2, 1, bias=False, dtype=DTYPE)
    with torch.no_grad():
        first.weight.fill_(1.)
        first.bias.zero_()
        second.weight.fill_(1.)
    prediction = second(torch.relu(first(torch.tensor([[1.]], dtype=DTYPE))))
    loss = (prediction - 0.).square().mean()
    loss.backward()
    before = first.weight.detach().clone()
    with torch.no_grad():
        first.weight.add_(first.weight.grad, alpha=-0.1)
    dead_w = torch.tensor(0., dtype=DTYPE, requires_grad=True)
    dead_b = torch.tensor(-1., dtype=DTYPE, requires_grad=True)
    dead_output = torch.relu(dead_w * torch.tensor([1., 2.], dtype=DTYPE) + dead_b)
    (dead_output - 1.).square().mean().backward()
    return {
        "same_units": {
            "input": 1., "target": 0., "prediction": prediction.item(), "loss": loss.item(),
            "weight_before": before.tolist(), "weight_grad": first.weight.grad.tolist(),
            "bias_grad": first.bias.grad.tolist(),
            "outgoing_grad": second.weight.grad.tolist(),
            "weight_after_one_partial_demonstration": first.weight.detach().tolist(),
            "note": "Only first-layer weights are changed here to display equal gradients; not a full training step.",
        },
        "dead_relu": {"inputs": [1., 2.], "w": 0., "b": -1.,
                      "outputs": dead_output.detach().tolist(),
                      "weight_grad": dead_w.grad.item(), "bias_grad": dead_b.grad.item()},
    }


def signal_observations(seed=SEED, batch=128, width=64, depth=6):
    """Same random directions at each scale. Probe gradients, no parameter fitting."""
    generator = torch.Generator(device="cpu").manual_seed(seed)
    base_x = torch.randn(batch, width, dtype=DTYPE, generator=generator)
    directions = [
        torch.randn(width, width, dtype=DTYPE, generator=generator)
        for _ in range(depth)
    ]
    cases = []
    for scale in [0.25, 1.0, 2.0]:
        x = base_x.clone().requires_grad_()
        h = x
        layers = [{"layer": 0, "second_moment": h.detach().square().mean().item(),
                   "mean": h.detach().mean().item()}]
        for index, direction in enumerate(directions, start=1):
            w = direction * (scale * math.sqrt(2.0 / width))
            h = torch.relu(h @ w.T)
            layers.append({"layer": index, "second_moment": h.detach().square().mean().item(),
                           "mean": h.detach().mean().item()})
        # The same scalar probe at each scale: mean of final activations, no target.
        probe = h.mean()
        probe.backward()
        cases.append({
            "scale": scale, "layers": layers, "probe": probe.item(),
            "input_gradient_rms": x.grad.square().mean().sqrt().item(),
        })
    return {
        "seed": seed, "batch": batch, "width": width, "depth": depth,
        "distribution": "independent standard normal draws scaled by scale*sqrt(2/width)",
        "bias": 0., "activation": "relu",
        "probe": "mean of all final activations",
        "same_input_and_weight_directions_across_scales": True,
        "training_performed": False, "cases": cases,
    }


def default_initialization_observations():
    # Match constructor RNG consumption, including bias, inside an isolated RNG scope.
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(SEED)
        layer = nn.Linear(4, 3, dtype=DTYPE)
        torch.manual_seed(SEED)
        expected_weight = torch.empty(3, 4, dtype=DTYPE).uniform_(-0.5, 0.5)
        expected_bias = torch.empty(3, dtype=DTYPE).uniform_(-0.5, 0.5)
    return {
        "seed": SEED, "fan_in": 4, "fan_out": 3, "default_bound": 0.5,
        "default_distribution_variance": 1.0 / 12,
        "relu_kaiming_distribution_variance": 0.5,
        "weight": layer.weight.detach().tolist(), "bias": layer.bias.detach().tolist(),
        "matches_uniform_constructor_sequence": bool(
            torch.allclose(layer.weight, expected_weight, atol=1e-15, rtol=0) and
            torch.allclose(layer.bias, expected_bias, atol=1e-15, rtol=0)),
    }


def regression_run(steps=100, learning_rate=0.05):
    if isinstance(steps, bool) or not isinstance(steps, int) or not 1 <= steps <= 10000:
        raise ValueError("steps must be an integer in [1, 10000]")
    if isinstance(learning_rate, bool) or not isinstance(learning_rate, (int, float)):
        raise ValueError("learning_rate must be finite and positive")
    if not math.isfinite(learning_rate) or learning_rate <= 0:
        raise ValueError("learning_rate must be finite and positive")
    x = torch.tensor(TRAIN_X, dtype=DTYPE).reshape(-1, 1)
    y = torch.tensor(TRAIN_Y, dtype=DTYPE).reshape(-1, 1)
    model = nn.Linear(1, 1, dtype=DTYPE, device="cpu")
    with torch.no_grad():
        model.weight.zero_()
        model.bias.zero_()
    optimizer = torch.optim.SGD(model.parameters(), lr=learning_rate, momentum=0,
                                weight_decay=0, foreach=False, fused=False)
    criterion = nn.MSELoss(reduction="mean")
    history = []
    for step in range(steps):
        optimizer.zero_grad(set_to_none=True)
        prediction = model(x)
        if prediction.shape != y.shape:
            raise ValueError("prediction and target must have identical shapes")
        loss = criterion(prediction, y)
        if not torch.isfinite(loss).item():
            raise FloatingPointError("nonfinite loss; no report saved")
        loss.backward()
        row = {
            "step": step,
            "weight": model.weight.item(), "bias": model.bias.item(),
            "loss": loss.item(),
            "weight_grad": model.weight.grad.item(), "bias_grad": model.bias.grad.item(),
        }
        optimizer.step()
        with torch.no_grad():
            row.update({
                "weight_after": model.weight.item(), "bias_after": model.bias.item(),
                "loss_after": criterion(model(x), y).item(),
            })
        if not all(math.isfinite(v) for v in row.values()):
            raise FloatingPointError("nonfinite update; no report saved")
        history.append(row)
    # Clear gradients, then evaluate the final state without another update.
    optimizer.zero_grad(set_to_none=True)
    final_prediction = model(x)
    final_loss = criterion(final_prediction, y)
    return {
        "data": {"x": TRAIN_X, "y": TRAIN_Y, "source": "original four training records from chapter 309"},
        "config": {"steps": steps, "learning_rate": learning_rate, "initial_weight": 0.,
                   "initial_bias": 0., "optimizer": "SGD", "momentum": 0.,
                   "weight_decay": 0., "reduction": "mean", "batch_size": 4,
                   "foreach": False, "fused": False, "dtype": str(DTYPE), "device": "cpu"},
        "scope": "Full-batch optimization on four constructed records; no validation or generalization claim.",
        "history": history,
        "final": {"weight": model.weight.item(), "bias": model.bias.item(),
                  "loss": final_loss.item(), "predictions": final_prediction.detach().squeeze(1).tolist(),
                  "gradients_cleared": all(p.grad is None for p in model.parameters())},
    }


def make_report():
    return {
        "metadata": {
            "python": platform.python_version(), "torch": torch.__version__, "numpy": np.__version__,
            "device": "cpu", "dtype": str(DTYPE), "seed": SEED,
            "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "linear_source_sha256": hashlib.sha256(inspect.getsource(nn.Linear).encode()).hexdigest(),
        },
        "modules": module_observations(),
        "activations": activation_observations(),
        "symmetry": symmetry_observations(),
        "signals": signal_observations(),
        "linear_default": default_initialization_observations(),
        "regression": regression_run(),
    }


def save_report(report, target: Path):
    """Create a new directory; refuse all existing paths, including empty folders."""
    target.mkdir(parents=True, exist_ok=False)
    with (target / "report.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    history = report["regression"]["history"]
    with (target / "regression-history.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(history[0]))
        writer.writeheader()
        writer.writerows(history)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, help="optional new directory; never overwrite")
    args = parser.parse_args()
    torch.set_num_threads(1)
    report = make_report()
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    if args.output_dir is not None:
        save_report(report, args.output_dir)
        print(f"Saved new directory: {args.output_dir}")


if __name__ == "__main__":
    main()
