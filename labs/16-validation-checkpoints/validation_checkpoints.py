"""CPU demonstrations of evaluation modes and exact, bounded training resumption."""

from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import io
import json
from pathlib import Path
import platform
import random

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset


CONFIG = {
    "seed": 37, "shuffle_seed": 901, "loader_seed": 902,
    "dtype": "float64", "device": "cpu", "batch_size": 2,
    "hidden": 4, "dropout": 0.25, "lr": 0.02, "momentum": 0.9,
    "step_size": 2, "gamma": 0.5, "total_steps": 6, "save_after": 3,
    "x_unit": 5.0, "y_unit": 10.0, "num_workers": 0,
}
DATA = {
    "training": [["t1", 1.0, 3.0], ["t2", 2.0, 5.0],
                 ["t3", 4.0, 8.0], ["t4", 5.0, 11.0]],
    "validation": [["v1", 3.0, 6.5], ["v2", 6.0, 12.5]],
    "meaning": "original constructed records: question count and minutes; no population claim",
}


def data_hash():
    return hashlib.sha256(json.dumps(DATA, sort_keys=True).encode()).hexdigest()


def configure():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)


def seed_all(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def capture_rng():
    name, keys, position, has_gauss, cached_gauss = np.random.get_state()
    return {
        "torch_cpu": torch.get_rng_state().clone(),
        "python": random.getstate(),
        # NumPy's ndarray is deliberately converted to a list for restricted loading.
        "numpy": {"name": name, "keys": keys.tolist(), "position": position,
                  "has_gauss": has_gauss, "cached_gauss": cached_gauss},
    }


def restore_rng(state):
    random.setstate(state["python"])
    n = state["numpy"]
    np.random.set_state((n["name"], np.array(n["keys"], dtype=np.uint32),
                         n["position"], n["has_gauss"], n["cached_gauss"]))
    torch.set_rng_state(state["torch_cpu"])


def arrays(rows):
    x = torch.tensor([[r[1] / CONFIG["x_unit"]] for r in rows], dtype=torch.float64)
    y = torch.tensor([[r[2] / CONFIG["y_unit"]] for r in rows], dtype=torch.float64)
    return x, y


class RecordedRegressor(nn.Module):
    def __init__(self):
        super().__init__()
        self.hidden = nn.Linear(1, CONFIG["hidden"], dtype=torch.float64)
        self.dropout = nn.Dropout(CONFIG["dropout"])
        self.output = nn.Linear(CONFIG["hidden"], 1, dtype=torch.float64)
        self.last_scale = None

    def forward(self, x):
        hidden = torch.relu(self.hidden(x))
        # Equivalent inverted Bernoulli masking, with the actual scale observable.
        scale = self.dropout(torch.ones_like(hidden))
        self.last_scale = scale.detach().clone()
        return self.output(hidden * scale)


class BatchStream:
    """Explicit in-process ordering: no worker or prefetch state to guess."""

    def __init__(self):
        self.shuffle_generator = torch.Generator().manual_seed(CONFIG["shuffle_seed"])
        self.loader_generator = torch.Generator().manual_seed(CONFIG["loader_seed"])
        self.permutation = []
        self.cursor = 0
        self.epoch = 0
        x, y = arrays(DATA["training"])
        self.dataset = TensorDataset(x, y, torch.arange(len(x)))

    def state_dict(self):
        return {"permutation": self.permutation.copy(), "cursor": self.cursor,
                "epoch": self.epoch,
                "shuffle_rng": self.shuffle_generator.get_state().clone(),
                "loader_rng": self.loader_generator.get_state().clone()}

    def load_state_dict(self, state):
        n = len(self.dataset)
        perm, cursor, epoch = state["permutation"], state["cursor"], state["epoch"]
        if (not isinstance(perm, list) or any(type(i) is not int for i in perm)
                or (perm and sorted(perm) != list(range(n)))
                or type(cursor) is not int or not 0 <= cursor <= len(perm)
                or type(epoch) is not int or epoch < 0
                or (not perm and (cursor != 0 or epoch != 0))):
            raise ValueError("invalid permutation, cursor, or epoch")
        self.permutation, self.cursor, self.epoch = perm.copy(), cursor, epoch
        self.shuffle_generator.set_state(state["shuffle_rng"])
        self.loader_generator.set_state(state["loader_rng"])

    def next_batch(self):
        if self.cursor == len(self.permutation):
            self.permutation = torch.randperm(
                len(self.dataset), generator=self.shuffle_generator).tolist()
            self.cursor = 0
            self.epoch += 1
        indices = self.permutation[self.cursor:self.cursor + CONFIG["batch_size"]]
        self.cursor += len(indices)
        # Iterator construction uses loader_generator, never the Dropout generator.
        # One explicit batch per iterator makes the checkpoint boundary unambiguous.
        loader = DataLoader(self.dataset, batch_sampler=[indices], num_workers=0,
                            generator=self.loader_generator)
        x, y, observed = next(iter(loader))
        assert observed.tolist() == indices
        return x, y, indices


def parameter_lists(model):
    return {name: p.detach().tolist() for name, p in model.named_parameters()}


def evaluate(model):
    # Preserve every submodule flag, including deliberately mixed modes.
    flags = [(module, module.training) for module in model.modules()]
    try:
        model.eval()
        with torch.no_grad():
            x, y = arrays(DATA["validation"])
            prediction = model(x)
            return {"prediction": prediction.tolist(),
                    "mse": ((prediction - y) ** 2).mean().item()}
    finally:
        for module, flag in flags:
            module.training = flag


class Trainer:
    def __init__(self):
        seed_all(CONFIG["seed"])
        self.model = RecordedRegressor()
        self.optimizer = torch.optim.SGD(self.model.parameters(), lr=CONFIG["lr"],
                                         momentum=CONFIG["momentum"], foreach=False)
        self.scheduler = torch.optim.lr_scheduler.StepLR(
            self.optimizer, step_size=CONFIG["step_size"], gamma=CONFIG["gamma"])
        self.stream = BatchStream()
        self.step = 0

    def train_step(self, validation=True, bad_validation=False):
        self.model.train()
        x, y, indices = self.stream.next_batch()
        before = parameter_lists(self.model)
        lr = self.optimizer.param_groups[0]["lr"]
        self.optimizer.zero_grad(set_to_none=True)
        prediction = self.model(x)
        scale = self.model.last_scale.tolist()
        loss = ((prediction - y) ** 2).mean()
        loss.backward()
        gradients = {n: p.grad.tolist() for n, p in self.model.named_parameters()}
        self.optimizer.step()
        self.scheduler.step()
        self.optimizer.zero_grad(set_to_none=True)
        self.step += 1
        record = {"step": self.step, "epoch": self.stream.epoch,
                  "permutation": self.stream.permutation.copy(), "cursor": self.stream.cursor,
                  "indices": indices, "ids": [DATA["training"][i][0] for i in indices],
                  "x": x.tolist(), "y": y.tolist(), "before": before,
                  "dropout_scale": scale, "prediction": prediction.detach().tolist(),
                  "loss": loss.item(), "gradients": gradients,
                  "momentum": {n: self.optimizer.state[p]["momentum_buffer"].tolist()
                               for n, p in self.model.named_parameters()},
                  "lr_used": lr, "lr_next": self.optimizer.param_groups[0]["lr"],
                  "scheduler_last_epoch": self.scheduler.last_epoch,
                  "after": parameter_lists(self.model)}
        if validation:
            if bad_validation:
                with torch.no_grad():
                    vx, vy = arrays(DATA["validation"])
                    vp = self.model(vx)
                    record["validation"] = {"prediction": vp.tolist(),
                                             "mse": ((vp-vy)**2).mean().item()}
            else:
                record["validation"] = evaluate(self.model)
        return record

    def run_until(self, end, **kwargs):
        if type(end) is not int or not self.step <= end <= CONFIG["total_steps"]:
            raise ValueError("end must be an integer between current and total steps")
        return [self.train_step(**kwargs) for _ in range(self.step, end)]

    def checkpoint(self):
        if any(p.grad is not None for p in self.model.parameters()):
            raise RuntimeError("save only at a cleared-gradient update boundary")
        return copy.deepcopy({
            "schema_version": 1, "config": CONFIG, "data_sha256": data_hash(),
            "model": self.model.state_dict(), "optimizer": self.optimizer.state_dict(),
            "scheduler": self.scheduler.state_dict(), "completed_steps": self.step,
            "stream": self.stream.state_dict(), "rng": capture_rng(),
            "training": self.model.training,
            "environment": {"python": platform.python_version(), "torch": str(torch.__version__),
                            "numpy": np.__version__, "device": "cpu", "dtype": "float64"},
        })


def restore(checkpoint, omit=None):
    # Optimizer loading may reuse state tensors. Each comparison needs its own copy.
    checkpoint = copy.deepcopy(checkpoint)
    if checkpoint["schema_version"] != 1 or checkpoint["config"] != CONFIG:
        raise ValueError("this lab requires its exact schema and configuration")
    if checkpoint["data_sha256"] != data_hash():
        raise ValueError("data changed since checkpoint")
    step = checkpoint["completed_steps"]
    if type(step) is not int or not 0 <= step <= CONFIG["total_steps"]:
        raise ValueError("invalid completed step count")
    trainer = Trainer()  # Construction may draw random values: do it before RNG restoration.
    trainer.model.load_state_dict(checkpoint["model"], strict=True)
    if omit != "scheduler":
        trainer.scheduler.load_state_dict(checkpoint["scheduler"])
    if omit != "optimizer":
        trainer.optimizer.load_state_dict(checkpoint["optimizer"])
    else:
        # Isolate loss of momentum rather than also resetting the current learning rate.
        trainer.optimizer.param_groups[0]["lr"] = checkpoint["optimizer"]["param_groups"][0]["lr"]
    trainer.stream.load_state_dict(checkpoint["stream"])
    if omit == "cursor":
        trainer.stream.cursor = 0
    trainer.step = step
    trainer.model.train(checkpoint["training"])
    if omit != "rng":
        restore_rng(checkpoint["rng"])
    return trainer


def serialize(checkpoint):
    buffer = io.BytesIO()
    torch.save(checkpoint, buffer)
    return buffer.getvalue()


def deserialize(raw):
    return torch.load(io.BytesIO(raw), map_location="cpu", weights_only=True)


def max_parameter_difference(left, right):
    return max(float(np.max(np.abs(np.asarray(left[k]) - np.asarray(right[k])))) for k in left)


def modes_probe():
    seed_all(11)
    x = torch.tensor([2., 4., 6., 8.], dtype=torch.float64, requires_grad=True)
    dropout = nn.Dropout(0.5)
    training_output = dropout(x)
    dropout.eval()
    eval_output = dropout(x)
    eval_output.sum().backward()
    dropout.train()
    with torch.no_grad():
        no_grad_output = dropout(x)
    batch = torch.tensor([[1., 2.], [3., 6.]], dtype=torch.float64)
    bn = nn.BatchNorm1d(2, eps=1e-5, momentum=0.25, dtype=torch.float64)
    with torch.no_grad():
        bn_output = bn(batch)
    bn.eval()
    with torch.no_grad():
        eval_bn = bn(batch)
    return {
        "dropout": {"x": x.detach().tolist(), "p": 0.5,
                    "training_output": training_output.detach().tolist(),
                    "eval_output": eval_output.detach().tolist(), "eval_input_gradient": x.grad.tolist(),
                    "no_grad_training_output": no_grad_output.tolist(),
                    "no_grad_requires_grad": no_grad_output.requires_grad,
                    "still_training": dropout.training},
        "batch_norm": {"input": batch.tolist(), "eps": bn.eps, "momentum": bn.momentum,
                       "batch_mean": batch.mean(0).tolist(),
                       "biased_variance": batch.var(0, unbiased=False).tolist(),
                       "unbiased_variance": batch.var(0, unbiased=True).tolist(),
                       "training_output": bn_output.tolist(), "eval_output": eval_bn.tolist(),
                       "running_mean": bn.running_mean.tolist(), "running_var": bn.running_var.tolist(),
                       "num_batches_tracked": bn.num_batches_tracked.item()},
    }


def metadata():
    return {"python": platform.python_version(), "torch": str(torch.__version__),
            "numpy": np.__version__, "device": "cpu", "dtype": "float64",
            "threads": torch.get_num_threads(), "deterministic_algorithms": True,
            "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def demo():
    configure()
    uninterrupted = Trainer()
    full = uninterrupted.run_until(CONFIG["total_steps"])
    interrupted = Trainer()
    prefix = interrupted.run_until(CONFIG["save_after"])
    raw = serialize(interrupted.checkpoint())
    loaded = deserialize(raw)
    resumed = restore(loaded)
    suffix = resumed.run_until(CONFIG["total_steps"])
    joined = prefix + suffix
    assert full == joined
    controls = {}
    for omitted in ["optimizer", "scheduler", "rng", "cursor"]:
        trainer = restore(loaded, omit=omitted)
        tail = trainer.run_until(CONFIG["total_steps"])
        controls[omitted] = {
            "history": tail, "first_different_step": next(
                (a["step"] for a, b in zip(tail, full[CONFIG["save_after"]:]) if a != b), None),
            "first_parameter_difference_step": next(
                (a["step"] for a, b in zip(tail, full[CONFIG["save_after"]:])
                 if a["after"] != b["after"]), None),
            "max_final_parameter_difference": max_parameter_difference(tail[-1]["after"], full[-1]["after"]),
        }
    no_validation = Trainer().run_until(CONFIG["total_steps"], validation=False)
    same_without_validation = all(
        {k: v for k, v in a.items() if k != "validation"} == b
        for a, b in zip(full, no_validation))
    wrong_validation = Trainer().run_until(CONFIG["total_steps"], bad_validation=True)
    report = {"metadata": metadata(), "config": CONFIG, "data": DATA,
              "data_sha256": data_hash(), "mode_probes": modes_probe(),
              "continuous": full, "resumed": joined,
              "checkpoint": {"sha256": hashlib.sha256(raw).hexdigest(),
                             "completed_steps": loaded["completed_steps"],
                             "permutation": loaded["stream"]["permutation"],
                             "cursor": loaded["stream"]["cursor"],
                             "epoch": loaded["stream"]["epoch"],
                             "rng_names": list(loaded["rng"])},
              "exact_history_equal": full == joined, "omitted_state_controls": controls,
              "validation_control": {"correct_validation_preserves_trajectory": same_without_validation,
                                     "wrong_training_mode_history": wrong_validation,
                                     "wrong_final_parameter_difference": max_parameter_difference(
                                         wrong_validation[-1]["after"], full[-1]["after"])} }
    return report, raw


def save_outputs(path, report, raw=None):
    # mkdir without exist_ok fails before any existing file can be overwritten.
    path.mkdir(parents=True, exist_ok=False)
    with (path / "report.json").open("x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")
    if raw is not None:
        with (path / "checkpoint-step3.pt").open("xb") as handle:
            handle.write(raw)
    history = report.get("continuous", report.get("resumed_tail", []))
    with (path / "history.csv").open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["step", "epoch", "cursor", "ids", "lr_used",
                                                    "lr_next", "loss", "validation_mse"])
        writer.writeheader()
        for row in history:
            writer.writerow({**{key: row[key] for key in ["step", "epoch", "cursor", "lr_used", "lr_next", "loss"]},
                             "ids": " ".join(row["ids"]), "validation_mse": row["validation"]["mse"]})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="new output directory; never overwrite")
    parser.add_argument("--resume", type=Path, help="load your trusted Lab 16 step-3 checkpoint")
    args = parser.parse_args()
    if args.output is not None and args.output.exists():
        parser.error("output directory already exists; choose a new directory")
    configure()
    if args.resume is None:
        report, raw = demo()
        summary = {"exact_history_equal": report["exact_history_equal"],
                   "correct_validation_preserves_trajectory": report["validation_control"]["correct_validation_preserves_trajectory"],
                   "last_validation_mse": report["continuous"][-1]["validation"]["mse"],
                   "omitted_state_final_differences": {k: v["max_final_parameter_difference"]
                                                        for k, v in report["omitted_state_controls"].items()}}
    else:
        raw_input = args.resume.read_bytes()
        checkpoint = deserialize(raw_input)
        trainer = restore(checkpoint)
        report = {"metadata": metadata(), "config": CONFIG, "data": DATA,
                  "source_checkpoint_sha256": hashlib.sha256(raw_input).hexdigest(),
                  "resumed_tail": trainer.run_until(CONFIG["total_steps"])}
        raw = None
        summary = {"resumed_steps": [r["step"] for r in report["resumed_tail"]]}
    if args.output is not None:
        save_outputs(args.output, report, raw)
    print(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
