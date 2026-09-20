"""Original CPU experiments: batches, loss contracts, optimizers and accumulation."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import platform

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from torch.utils.data import DataLoader, Dataset

DTYPE = torch.float64
SEED = 20260919
ROWS = [("t1", 1., 3.), ("t2", 2., 5.), ("t3", 4., 8.), ("t4", 5., 11.)]


class PracticeDataset(Dataset):
    def __len__(self):
        return len(ROWS)

    def __getitem__(self, index):
        record_id, questions, minutes = ROWS[index]
        return {"id": record_id, "x": torch.tensor([questions], dtype=DTYPE),
                "y": torch.tensor([minutes], dtype=DTYPE)}


def collate_records(rows):
    if not rows:
        raise ValueError("cannot collate an empty list")
    return {
        "id": [row["id"] for row in rows],
        "x": torch.tensor([[row["questions"]] for row in rows], dtype=DTYPE),
        "y": torch.tensor([[row["minutes"]] for row in rows], dtype=DTYPE),
    }


def batch_observations():
    dataset = PracticeDataset()
    loader = DataLoader(dataset, batch_size=3, shuffle=False, num_workers=0)
    batches = []
    with torch.no_grad():
        for batch in loader:
            errors = (2 * batch["x"] - batch["y"]).square()
            batches.append({"ids": batch["id"], "x": batch["x"].tolist(), "y": batch["y"].tolist(),
                            "shape": list(batch["x"].shape), "count": len(batch["id"]),
                            "squared_error_sum": errors.sum().item(), "mean": errors.mean().item()})
    generator = torch.Generator().manual_seed(SEED)
    shuffled = DataLoader(dataset, batch_size=3, shuffle=True, generator=generator, num_workers=0)
    epochs = [[batch["id"] for batch in shuffled] for _ in range(2)]
    dropped = list(DataLoader(dataset, batch_size=3, shuffle=False, drop_last=True, num_workers=0))
    return {
        "data": [list(row) for row in ROWS], "batch_size": 3, "num_workers": 0,
        "fixed_prediction": "2*x", "parameters_updated": False,
        "batches": batches,
        "weighted_mean": sum(row["squared_error_sum"] for row in batches) / sum(row["count"] for row in batches),
        "wrong_mean_of_batch_means": sum(row["mean"] for row in batches) / len(batches),
        "shuffle_seed": SEED, "shuffled_epochs": epochs,
        "drop_last_ids": [batch["id"] for batch in dropped],
    }


def checked_ce(logits, target, *, weight=None, ignore_index=-100, reduction="mean"):
    """Deliberately limited to 2D [N,C], with explicit valid-target checks."""
    if logits.ndim != 2 or logits.shape[0] == 0 or logits.shape[1] < 2:
        raise ValueError("logits must have nonempty [N,C] shape with C>=2")
    if not logits.is_floating_point() or not torch.isfinite(logits).all().item():
        raise ValueError("logits must be finite floating-point values")
    if reduction not in {"none", "sum", "mean"}:
        raise ValueError("unknown reduction")
    if target.device != logits.device:
        raise ValueError("target and logits must use the same device")
    if weight is not None:
        if (weight.shape != (logits.shape[1],) or weight.dtype != logits.dtype
                or weight.device != logits.device or not torch.isfinite(weight).all().item()
                or (weight < 0).any().item()):
            raise ValueError("weight must be a finite nonnegative [C] tensor matching logits dtype/device")
    if target.shape == logits.shape:
        if ignore_index != -100:
            raise ValueError("custom ignore_index is not used for soft labels")
        if not target.is_floating_point() or not torch.isfinite(target).all().item():
            raise ValueError("soft labels must be finite floating-point values")
        if (target < 0).any().item() or (target > 1).any().item():
            raise ValueError("soft labels must lie in [0,1]")
        if not torch.allclose(target.sum(dim=1), torch.ones_like(target[:, 0]), atol=1e-10, rtol=1e-7):
            raise ValueError("soft-label rows must sum to 1")
    else:
        if target.shape != (logits.shape[0],) or target.dtype != torch.int64:
            raise ValueError("index targets must be int64 with shape [N]")
        valid = target != ignore_index
        if not valid.any().item():
            raise ValueError("no valid targets; choose an explicit caller policy")
        selected = target[valid]
        if (selected < 0).any().item() or (selected >= logits.shape[1]).any().item():
            raise ValueError("class index outside [0,C)")
        if reduction == "mean" and weight is not None and weight[selected].sum().item() <= 0:
            raise ValueError("weighted mean has zero denominator")
    return F.cross_entropy(logits, target, weight=weight, ignore_index=ignore_index, reduction=reduction)


def checked_masked_bce(logits, target, mask=None):
    """Select valid entries first, then validate and average those entries."""
    if logits.shape != target.shape or logits.numel() == 0:
        raise ValueError("logits and target must have identical nonempty shapes")
    if not logits.is_floating_point() or not target.is_floating_point():
        raise ValueError("BCE inputs and targets must be floating point")
    if logits.device != target.device:
        raise ValueError("BCE inputs and targets must have same device")
    if mask is None:
        mask = torch.ones_like(target, dtype=torch.bool)
    if mask.dtype != torch.bool or mask.shape != target.shape or mask.device != target.device:
        raise ValueError("mask must be bool, same shape/device as target")
    if not mask.any().item():
        raise ValueError("no valid binary targets")
    z, y = logits[mask], target[mask]
    if not torch.isfinite(z).all().item() or not torch.isfinite(y).all().item():
        raise ValueError("valid entries must be finite")
    if (y < 0).any().item() or (y > 1).any().item():
        raise ValueError("valid binary targets must lie in [0,1]")
    return F.binary_cross_entropy_with_logits(z, y, reduction="mean")


def loss_observations():
    data = [[math.log(2), 0., 0.], [0., math.log(2), 0.]]
    z = torch.tensor(data, dtype=DTYPE, requires_grad=True)
    labels = torch.tensor([0, 2], dtype=torch.int64)
    per_item = checked_ce(z, labels, reduction="none")
    loss = per_item.mean()
    loss.backward()
    soft = torch.tensor([[.5, .25, .25], [.1, .7, .2]], dtype=DTYPE)
    soft_z = torch.tensor(data, dtype=DTYPE, requires_grad=True)
    soft_loss = checked_ce(soft_z, soft)
    soft_loss.backward()
    weights = torch.tensor([1., 2., 3.], dtype=DTYPE)
    padded_z = torch.tensor(data + [[1., 2., 3.]], dtype=DTYPE, requires_grad=True)
    padded_labels = torch.tensor([0, 2, -100], dtype=torch.int64)
    masked = checked_ce(padded_z, padded_labels)
    masked.backward()
    binary_z = torch.tensor([1000., -1000., 0., math.log(3)], dtype=DTYPE, requires_grad=True)
    binary_y = torch.tensor([0., 1., 1., 1.], dtype=DTYPE)
    binary_per = F.binary_cross_entropy_with_logits(binary_z, binary_y, reduction="none")
    binary_loss = checked_masked_bce(binary_z, binary_y)
    binary_loss.backward()
    mask = torch.tensor([[True, False], [True, True]])
    mask_z = torch.zeros(2, 2, dtype=DTYPE, requires_grad=True)
    mask_y = torch.tensor([[1., 0.], [0., 1.]], dtype=DTYPE)
    mask_loss = checked_masked_bce(mask_z, mask_y, mask)
    mask_loss.backward()
    token_z = torch.tensor([data, [[1., 2., 3.], [0., math.log(2), 0.]]], dtype=DTYPE)
    token_y = torch.tensor([[0, 2], [-100, 1]], dtype=torch.int64)
    token_loss = checked_ce(token_z.reshape(-1, 3), token_y.reshape(-1))
    return {
        "logits": data, "index_targets": labels.tolist(),
        "probabilities": z.detach().softmax(dim=1).tolist(),
        "ce_index": {"per_item": per_item.detach().tolist(), "mean": loss.item(), "gradient": z.grad.tolist()},
        "ce_soft": {"targets": soft.tolist(), "mean": soft_loss.item(), "gradient": soft_z.grad.tolist()},
        "wrong_softmax_then_ce": checked_ce(z.detach().softmax(dim=1), labels).item(),
        "weighted_ce": {"weights": weights.tolist(),
                        "index_mean": checked_ce(z.detach(), labels, weight=weights).item(),
                        "index_sum": checked_ce(z.detach(), labels, weight=weights, reduction="sum").item(),
                        "index_denominator": 4.,
                        "soft_mean": checked_ce(z.detach(), soft, weight=weights).item(),
                        "soft_denominator": 2},
        "ce_ignore": {"logits": padded_z.detach().tolist(), "targets": padded_labels.tolist(),
                      "valid_count": 2, "mean": masked.item(), "gradient": padded_z.grad.tolist()},
        "bce_extreme": {"logits": binary_z.detach().tolist(), "targets": binary_y.tolist(),
                        "per_element": binary_per.detach().tolist(), "mean": binary_loss.item(),
                        "gradient": binary_z.grad.tolist()},
        "bce_mask": {"logits": mask_z.detach().tolist(), "targets": mask_y.tolist(),
                     "mask": mask.tolist(), "valid_count": 3, "mean": mask_loss.item(),
                     "wrong_zero_then_mean": (math.log(2) * 3 / 4),
                     "gradient": mask_z.grad.tolist()},
        "token_layout": {"logits_shape": list(token_z.shape), "logits": token_z.tolist(),
                         "targets": token_y.tolist(), "valid_count": 3, "mean": token_loss.item(),
                         "mean_of_sequence_means": 1.25 * math.log(2)},
    }


def optimizer_probe(name, gradients=(2., -1., 3.), *, decay=0.0):
    p = nn.Parameter(torch.tensor(1., dtype=DTYPE))
    common = {"lr": .1, "weight_decay": decay, "foreach": False, "fused": False}
    if name == "sgd":
        optimizer = torch.optim.SGD([p], **common)
    elif name == "momentum":
        optimizer = torch.optim.SGD([p], momentum=.9, dampening=0, **common)
    elif name == "adam":
        optimizer = torch.optim.Adam([p], betas=(.9, .99), eps=1e-8, **common)
    elif name == "adamw":
        optimizer = torch.optim.AdamW([p], betas=(.9, .99), eps=1e-8, **common)
    else:
        raise ValueError("unknown optimizer")
    history = []
    for step, gradient in enumerate(gradients, start=1):
        optimizer.zero_grad(set_to_none=True)
        before = p.item()
        # This is an explicit supplied-gradient probe, not a fitted data model.
        p.grad = torch.tensor(gradient, dtype=DTYPE)
        optimizer.step()
        state = optimizer.state[p]
        history.append({"step": step, "supplied_gradient": gradient, "before": before, "after": p.item(),
                        "state": {key: value.item() if isinstance(value, torch.Tensor) else value
                                  for key, value in state.items()}})
    return {"name": name, "lr": .1, "initial": 1., "decay": decay,
            "momentum": .9 if name == "momentum" else 0.,
            "betas": [.9, .99] if name in {"adam", "adamw"} else None,
            "eps": 1e-8 if name in {"adam", "adamw"} else None,
            "scope": "supplied-gradient algorithm probe, not a training curve",
            "history": history}


def accumulation_probe(mode):
    x = torch.tensor([[row[1]] for row in ROWS], dtype=DTYPE)
    y = torch.tensor([[row[2]] for row in ROWS], dtype=DTYPE)
    model = nn.Linear(1, 1, dtype=DTYPE)
    with torch.no_grad():
        model.weight.zero_()
        model.bias.zero_()
    optimizer = torch.optim.SGD(model.parameters(), lr=.05, foreach=False, fused=False)
    optimizer.zero_grad(set_to_none=True)
    if mode == "large":
        F.mse_loss(model(x), y).backward()
    elif mode in {"weighted", "wrong_equal", "separate_updates"}:
        for part in [slice(0, 3), slice(3, 4)]:
            loss_sum = F.mse_loss(model(x[part]), y[part], reduction="sum")
            count = y[part].numel()
            if mode == "weighted":
                (loss_sum / y.numel()).backward()
            elif mode == "wrong_equal":
                (loss_sum / count / 2).backward()
            else:
                optimizer.zero_grad(set_to_none=True)
                (loss_sum / count).backward()
                optimizer.step()
    else:
        raise ValueError("unknown accumulation mode")
    gradients = [model.weight.grad.item(), model.bias.grad.item()]
    if mode != "separate_updates":
        optimizer.step()
    with torch.no_grad():
        final_loss = F.mse_loss(model(x), y).item()
    return {"mode": mode, "microbatch_sizes": [4] if mode == "large" else [3, 1],
            "optimizer_steps": 2 if mode == "separate_updates" else 1,
            "last_or_accumulated_gradient": gradients,
            "weight": model.weight.item(), "bias": model.bias.item(), "loss": final_loss}


def schedule_probe():
    p = nn.Parameter(torch.tensor(1., dtype=DTYPE))
    optimizer = torch.optim.SGD([p], lr=.1, foreach=False, fused=False)
    scheduler = torch.optim.lr_scheduler.StepLR(optimizer, step_size=2, gamma=.5)
    history = []
    for step in range(5):
        optimizer.zero_grad(set_to_none=True)
        p.grad = torch.tensor(1., dtype=DTYPE)
        before = p.item()
        used = optimizer.param_groups[0]["lr"]
        optimizer.step()
        scheduler.step()
        history.append({"step": step + 1, "gradient": 1., "before": before, "after": p.item(),
                        "lr_used": used, "lr_next": optimizer.param_groups[0]["lr"]})
    return {"unit": "one scheduler.step after each optimizer.step",
            "step_size": 2, "gamma": .5, "history": history}


def report():
    return {
        "metadata": {"python": platform.python_version(), "numpy": np.__version__,
                     "torch": torch.__version__, "dtype": str(DTYPE), "device": "cpu",
                     "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
        "batches": batch_observations(),
        "losses": loss_observations(),
        "optimizers": [optimizer_probe(name) for name in ["sgd", "momentum", "adam", "adamw"]],
        "decay": [optimizer_probe(name, gradients=(0.,), decay=.1) for name in ["adam", "adamw"]],
        "accumulation": [accumulation_probe(mode) for mode in
                         ["large", "weighted", "wrong_equal", "separate_updates"]],
        "scheduler": schedule_probe(),
    }


def save(result, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    with (directory / "report.json").open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    with (directory / "optimizer-probes.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["name", "step", "supplied_gradient", "before", "after"])
        writer.writeheader()
        for probe in result["optimizers"]:
            for row in probe["history"]:
                writer.writerow({"name": probe["name"], **{k: row[k] for k in writer.fieldnames if k != "name"}})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, help="optional new directory; existing paths rejected")
    args = parser.parse_args()
    torch.set_num_threads(1)
    result = report()
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    if args.output_dir is not None:
        save(result, args.output_dir)
        print(f"Saved new directory: {args.output_dir}")


if __name__ == "__main__":
    main()
