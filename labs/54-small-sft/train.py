"""Fixed CPU SFT: same inputs, two objectives, complete new-stage checkpoints.

New heldout is evaluated only by --finalize after both selected hashes are saved.
"""
from __future__ import annotations
import argparse
import copy
import importlib.util
import json
import math
from pathlib import Path
import platform
import random
import sys
import time

import torch

import protocol as p

HERE, ROOT = p.HERE, p.ROOT
BASE = ROOT / "labs/30-first-lm-training/outputs/formal-20260920/best-for-generation.pt"
BASE_SHA = "9cfc1e6f51795a71918c2497872f1869aacd9c8bf11d04907860c315b2b7429b"
LAB30_PATH = ROOT / "labs/30-first-lm-training/train.py"
LAB30_SHA = "4dc8bde705c8cc052e82add39a83e74c1a1ebe2b538d9d32e695fe0b89316be4"
SCHEMA = "lab54-sft-training-v1"
INFERENCE_SCHEMA = "lab54-sft-inference-v1"


def load_lab30():
    if p.sha(LAB30_PATH) != LAB30_SHA:
        raise ValueError("fixed Lab30 source changed")
    name = "lab54_fixed_lab30"
    spec = importlib.util.spec_from_file_location(name, LAB30_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


old = load_lab30()
decoder = old.decoder


def write_json(path, value):
    with Path(path).open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")


def save_pt(path, value):
    with Path(path).open("xb") as handle:
        torch.save(value, handle)


def load_pt(path):
    return torch.load(Path(path), map_location="cpu", weights_only=True)


def model_hash(weights):
    digest = __import__("hashlib").sha256()
    for name in sorted(weights):
        tensor = weights[name].detach().contiguous().cpu()
        digest.update(json.dumps([name, str(tensor.dtype), list(tensor.shape)], separators=(",", ":")).encode())
        digest.update(bytes(tensor.view(torch.uint8).flatten().tolist()))
    return digest.hexdigest()


def environment():
    return {"python": platform.python_version(), "torch": str(torch.__version__), "device": "cpu", "dtype": "float64",
            "threads": torch.get_num_threads(), "deterministic_algorithms": torch.are_deterministic_algorithms_enabled()}


def read_config():
    config = p.read_json(HERE / "config.json")
    approved = p.read_json(ROOT / "research/reading/sft-training-design-config.json")
    approved["schema"] = "lab54-config-v1"
    approved["status"] = "approved_fixed_training_config"
    approved["design_freeze_sha256"] = "627429e95c63271e851a799c1a41c439f9ba529f2d3fd79dcd75ddfacc08b47b"
    approved["data"]["candidate_path"] = "labs/54-small-sft/data/dialogues.json"
    if config != approved:
        raise ValueError("runtime config differs from the approved fixed design")
    return config


def model_config(config):
    return {k: config["model"][k] for k in ("vocab_size", "context", "width", "heads", "hidden", "layers", "eps", "tie_weights")}


def fresh_expanded_model(config):
    if p.sha(BASE) != BASE_SHA:
        raise ValueError("Lab30 selected base checkpoint SHA changed")
    base = load_pt(BASE)
    if base["schema"] != "lab30-inference-v1" or base["step"] != 60 or len(base["vocabulary"]) != 283:
        raise ValueError("unexpected Lab30 base identity")
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(config["training"]["global_seed"])
        model = decoder.TinyDecoder(decoder.Config(**model_config(config)))
    generator = torch.Generator(device="cpu").manual_seed(config["vocabulary"]["new_embedding_and_head_rows_seed"])
    with torch.no_grad():
        current = model.state_dict()
        for name, source in base["model"].items():
            if name in ("token_embedding.weight", "head.weight"):
                current[name][:283].copy_(source)
            else:
                current[name].copy_(source)
        for name in ("token_embedding.weight", "head.weight"):
            rows = torch.empty(42, 32, dtype=torch.float32)
            torch.nn.init.normal_(rows, mean=0.0, std=0.1, generator=generator)
            current[name][283:].copy_(rows.to(torch.float64))
    return model, base


def validate_weights(weights, model):
    expected = model.state_dict()
    if not isinstance(weights, dict) or weights.keys() != expected.keys():
        raise ValueError("checkpoint model keys differ")
    for name, tensor in weights.items():
        if (not isinstance(tensor, torch.Tensor) or tensor.shape != expected[name].shape
                or tensor.dtype != torch.float64 or tensor.device.type != "cpu" or not torch.isfinite(tensor).all()):
            raise ValueError(f"bad model tensor: {name}")


class Trainer:
    def __init__(self, branch):
        if branch not in p.BRANCHES:
            raise ValueError("unknown branch")
        self.branch, self.config = branch, read_config()
        cfg = self.config["training"]
        random.seed(cfg["global_seed"])
        decoder.configure_cpu(cfg["global_seed"])
        self.data = p.read_json(HERE / "data/dialogues.json")
        if p.sha(HERE / "data/dialogues.json") != self.config["data"]["sha256"]:
            raise ValueError("fixed SFT data SHA changed")
        base_vocabulary = p.read_json(BASE.parent / "vocabulary.json")
        self.vocabulary = p.build_vocabulary(self.data, base_vocabulary)
        if self.vocabulary != p.read_json(HERE / "vocabulary.json") or len(self.vocabulary) != 325:
            raise ValueError("vocabulary rows differ from fixed train-only vocabulary")
        self.samples = p.make_samples(self.data, self.vocabulary)
        self.model, self.base = fresh_expanded_model(self.config)
        self.initial_model = copy.deepcopy(self.model.state_dict())
        self.initial_model_sha = model_hash(self.initial_model)
        self.model_config = model_config(self.config)
        self.optimizer = torch.optim.AdamW(self.model.parameters(), lr=cfg["learning_rate"], betas=tuple(cfg["betas"]),
                                           eps=cfg["eps"], weight_decay=cfg["weight_decay"], foreach=False)
        self.stream = old.BatchStream(len(self.samples["train"]), cfg["batch_size"], cfg["shuffle_seed"])
        self.step, self.history, self.evaluations, self.best = 0, [], [], None
        self.identity = {"branch": branch, "base_checkpoint_sha256": BASE_SHA, "initial_model_tensor_sha256": self.initial_model_sha,
                         "lab30_source_sha256": LAB30_SHA, "decoder_sha256": old.DECODER_SHA256,
                         "trainer_sha256": p.sha(Path(__file__)), "protocol_sha256": p.sha(HERE / "protocol.py"),
                         "data_sha256": p.sha(HERE / "data/dialogues.json"), "config_sha256": p.sha(HERE / "config.json"),
                         "vocabulary_file_sha256": p.sha(HERE / "vocabulary.json"), "vocabulary_canonical_sha256": p.canonical_sha(self.vocabulary)}

    def start(self):
        if self.step or self.evaluations:
            raise ValueError("start only once for fresh SFT")
        self.record_evaluation()

    def record_evaluation(self):
        row = {"step": self.step, "train": p.evaluate(self.model, self.samples["train"]),
               "validation": p.evaluate(self.model, self.samples["validation"])}
        self.evaluations.append(row)
        value = row["validation"]["mean_nll"]
        if self.best is None or value < self.best["validation_mean_nll"]:
            self.best = {"step": self.step, "validation_mean_nll": value, "model": copy.deepcopy(self.model.state_dict())}

    def train_step(self):
        if not self.evaluations or self.step >= 240:
            raise ValueError("start first and stay within240 steps")
        indices = self.stream.next_indices()
        rows = [self.samples["train"][i] for i in indices]
        inputs, targets = p.collate(rows, self.branch)
        self.model.train()
        self.optimizer.zero_grad(set_to_none=True)
        logits = self.model(inputs)
        loss = decoder.language_loss(logits, targets)
        if not torch.isfinite(loss):
            raise ValueError("non-finite loss")
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0, error_if_nonfinite=True)
        self.optimizer.step()
        self.optimizer.zero_grad(set_to_none=True)
        self.step += 1
        counts = p.target_counts(rows, inputs.shape[1])
        self.history.append({"step": self.step, "epoch": self.stream.epoch, "sample_indices": indices,
                             "sample_ids": [r["id"] for r in rows], "batch_shape": list(inputs.shape), **counts,
                             "scored_targets": int((targets != p.IGNORE).sum()),
                             "objective_mean_nll_before_update": float(loss.detach()),
                             "gradient_norm_before_clip": float(norm), "learning_rate": self.config["training"]["learning_rate"]})
        if self.step % 20 == 0:
            self.record_evaluation()

    def train_until(self, step):
        if type(step) is not int or not self.step <= step <= 240:
            raise ValueError("until-step is absolute within current step..240")
        traces = {}
        while self.step < step:
            self.train_step()
            if self.step in (83, 84, 85):
                traces[self.step] = self.checkpoint()
        return traces

    def checkpoint(self):
        if not self.evaluations or any(parameter.grad is not None for parameter in self.model.parameters()):
            raise ValueError("save after start/update with cleared gradients")
        return copy.deepcopy({"schema": SCHEMA, "branch": self.branch, "config": self.config, "identity": self.identity,
                              "model_config": self.model_config, "vocabulary": self.vocabulary, "environment": environment(),
                              "step": self.step, "model": self.model.state_dict(), "optimizer": self.optimizer.state_dict(),
                              "sampler": self.stream.state_dict(), "torch_rng": torch.get_rng_state(), "python_rng": random.getstate(),
                              "model_training": self.model.training, "history": self.history, "evaluations": self.evaluations,
                              "best": self.best, "new_heldout_evaluated": False})

    @classmethod
    def restore(cls, state):
        required = {"schema", "branch", "config", "identity", "model_config", "vocabulary", "environment", "step", "model",
                    "optimizer", "sampler", "torch_rng", "python_rng", "model_training", "history", "evaluations", "best", "new_heldout_evaluated"}
        if not isinstance(state, dict) or set(state) != required or state["schema"] != SCHEMA:
            raise ValueError("not a complete Lab54 checkpoint; base and best-only weights are not resumable")
        state = copy.deepcopy(state)
        trainer = cls(state["branch"])
        for name in ("config", "identity", "model_config", "vocabulary"):
            if state[name] != getattr(trainer, name):
                raise ValueError(f"checkpoint {name} differs from current fixed experiment")
        if state["environment"] != environment() or state["new_heldout_evaluated"] is not False:
            raise ValueError("environment or heldout training-state contract differs")
        step = state["step"]
        if type(step) is not int or not 0 <= step <= 240 or len(state["history"]) != step:
            raise ValueError("step/history mismatch")
        replay = old.BatchStream(24, 4, trainer.config["training"]["shuffle_seed"])
        for number, history in enumerate(state["history"], 1):
            indices = replay.next_indices()
            rows = [trainer.samples["train"][i] for i in indices]
            width = max(len(r["inputs"]) for r in rows)
            expected = {"step": number, "epoch": replay.epoch, "sample_indices": indices, "sample_ids": [r["id"] for r in rows],
                        "batch_shape": [len(rows), width], **p.target_counts(rows, width),
                        "scored_targets": sum(sum(t != p.IGNORE for t in r[trainer.branch]) for r in rows),
                        "learning_rate": trainer.config["training"]["learning_rate"]}
            if any(history.get(k) != v for k, v in expected.items()):
                raise ValueError("history schedule/count identity mismatch")
            if any(not math.isfinite(history[k]) for k in ("objective_mean_nll_before_update", "gradient_norm_before_clip")):
                raise ValueError("history has non-finite values")
        if not old.equal_state(state["sampler"], replay.state_dict()):
            raise ValueError("sampler does not match recorded fixed schedule")
        expected_steps = list(range(0, step + 1, 20))
        if [row["step"] for row in state["evaluations"]] != expected_steps:
            raise ValueError("evaluation schedule mismatch")
        for evaluation in state["evaluations"]:
            for split in ("train", "validation"):
                item = evaluation[split]
                expected_count = p.target_counts(trainer.samples[split])["assistant_only_targets"]
                if (item["targets"] != expected_count or not math.isfinite(item["nll_sum"])
                        or not math.isclose(item["nll_sum"] / item["targets"], item["mean_nll"], rel_tol=1e-14, abs_tol=1e-14)):
                    raise ValueError("common evaluation target/denominator mismatch")
        selected = min(state["evaluations"], key=lambda row: row["validation"]["mean_nll"])
        if (state["best"]["step"] != selected["step"]
                or state["best"]["validation_mean_nll"] != selected["validation"]["mean_nll"]):
            raise ValueError("best selection mismatch")
        validate_weights(state["model"], trainer.model)
        validate_weights(state["best"]["model"], trainer.model)
        optimizer = state["optimizer"]
        expected_groups = trainer.optimizer.state_dict()["param_groups"]
        if optimizer.get("param_groups") != expected_groups:
            raise ValueError("optimizer parameter groups/config differ")
        expected_ids = expected_groups[0]["params"]
        if set(optimizer.get("state", {})) != (set(expected_ids) if step else set()):
            raise ValueError("optimizer state is incomplete")
        for ident, parameter in zip(expected_ids, trainer.model.parameters()):
            if not step:
                break
            item = optimizer["state"][ident]
            if set(item) != {"step", "exp_avg", "exp_avg_sq"} or float(item["step"]) != step:
                raise ValueError("optimizer moment step mismatch")
            for key in ("exp_avg", "exp_avg_sq"):
                tensor = item[key]
                if tensor.shape != parameter.shape or tensor.dtype != torch.float64 or not torch.isfinite(tensor).all():
                    raise ValueError("bad optimizer moment")
        trainer.model.load_state_dict(state["model"])
        trainer.optimizer.load_state_dict(optimizer)
        trainer.stream.load_state_dict(state["sampler"])
        trainer.step, trainer.history, trainer.evaluations, trainer.best = step, state["history"], state["evaluations"], state["best"]
        if type(state["model_training"]) is not bool:
            raise ValueError("invalid model training flag")
        trainer.model.train(state["model_training"])
        torch.set_rng_state(state["torch_rng"])
        random.setstate(state["python_rng"])
        return trainer


def save_run(destination, trainer, traces, elapsed):
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=False)
    report = {"schema": "lab54-training-report-v1", "branch": trainer.branch, "identity": trainer.identity,
              "environment": environment(), "config": trainer.config, "step": trainer.step,
              "parameters": sum(x.numel() for x in trainer.model.parameters()), "new_heldout_evaluated": False,
              "data": {split: {"conversations": len(rows), **p.target_counts(rows)} for split, rows in trainer.samples.items()},
              "history": trainer.history, "evaluations_common_assistant": trainer.evaluations,
              "selected_step": trainer.best["step"], "selected_validation_mean_nll": trainer.best["validation_mean_nll"],
              "selected_model_tensor_sha256": model_hash(trainer.best["model"]),
              "trained_input_presentations": sum(x["input_tokens"] for x in trainer.history),
              "trained_scored_target_presentations": sum(x["scored_targets"] for x in trainer.history),
              "elapsed_seconds_training_and_scheduled_evaluation": elapsed}
    write_json(destination / "report.json", report)
    save_pt(destination / "last.pt", trainer.checkpoint())
    save_pt(destination / "best-for-generation.pt", {"schema": INFERENCE_SCHEMA, "identity": trainer.identity,
            "model_config": trainer.model_config, "vocabulary": trainer.vocabulary, "step": trainer.best["step"],
            "model": trainer.best["model"], "protocol": trainer.config["generation"]})
    save_pt(destination / "expanded-step0.pt", {"schema": INFERENCE_SCHEMA, "identity": trainer.identity,
            "model_config": trainer.model_config, "vocabulary": trainer.vocabulary, "step": 0,
            "model": trainer.initial_model, "protocol": trainer.config["generation"]})
    for step, trace in traces.items():
        save_pt(destination / f"step-{step}.pt", trace)
    write_json(destination / "sha256.json", {path.name: p.sha(path) for path in sorted(destination.iterdir()) if path.is_file()})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--branch", choices=p.BRANCHES)
    parser.add_argument("--resume", type=Path)
    parser.add_argument("--until-step", type=int, default=240)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--finalize", action="store_true")
    parser.add_argument("--full-run", type=Path)
    parser.add_argument("--assistant-run", type=Path)
    args = parser.parse_args()
    try:
        if args.output.exists():
            raise ValueError("output directory already exists; never overwrite")
        if args.finalize:
            if args.branch or args.resume or not args.full_run or not args.assistant_run or args.until_step != 240:
                raise ValueError("finalize requires two complete runs and no branch/resume/partial flag")
            from reports import finalize
            result = finalize(args.full_run, args.assistant_run, args.output)
            print(json.dumps(result, ensure_ascii=False))
            return
        if args.full_run or args.assistant_run or bool(args.branch) == bool(args.resume):
            raise ValueError("choose exactly one branch or resume")
        trainer = Trainer.restore(load_pt(args.resume)) if args.resume else Trainer(args.branch)
        started = time.perf_counter()
        if not args.resume:
            trainer.start()
        traces = trainer.train_until(args.until_step)
        elapsed = time.perf_counter() - started
        report = save_run(args.output, trainer, traces, elapsed)
        print(json.dumps({"branch": trainer.branch, "step": trainer.step, "selected_step": trainer.best["step"],
                          "selected_validation_nll": trainer.best["validation_mean_nll"], "new_heldout_evaluated": False,
                          "elapsed_seconds": elapsed, "output": str(args.output.resolve())}, ensure_ascii=False))
    except (ValueError, OSError, KeyError, TypeError, RuntimeError, AssertionError) as exc:
        parser.exit(2, f"Lab54: {exc}\n")


if __name__ == "__main__":
    main()
