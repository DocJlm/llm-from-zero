"""Train the existing Lab28 decoder on original, document-split Chinese notes.

CPU/float64 only. No downloads. Files are written only with --output, into a
new directory. This is a character prediction experiment, not a chat model.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import copy
import csv
from dataclasses import asdict, dataclass
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import platform
import random
import sys
import time

import torch
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DECODER_PATH = ROOT / "labs/28-transformer-block/decoder.py"
DECODER_SHA256 = "446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1"
DATA_PATH = HERE / "data/notes.jsonl"
SPECIALS = ["<pad>", "<unk>", "<bos>", "<eos>"]
PAD, UNK, BOS, EOS = range(4)
IGNORE = -100
SCHEMA = "lab30-training-v1"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_hash(value) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def load_decoder():
    if not DECODER_PATH.is_file() or sha256(DECODER_PATH) != DECODER_SHA256:
        raise ValueError("Lab28 decoder is missing or its SHA256 changed; use the matching course checkout")
    name = "lab30_fixed_decoder"
    spec = importlib.util.spec_from_file_location(name, DECODER_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


decoder = load_decoder()


@dataclass(frozen=True)
class TrainConfig:
    steps: int = 200
    context: int = 32
    width: int = 32
    heads: int = 4
    hidden: int = 128
    layers: int = 2
    batch_size: int = 4
    eval_every: int = 20
    seed: int = 20260920
    shuffle_seed: int = 7101
    learning_rate: float = 0.003
    beta1: float = 0.9
    beta2: float = 0.95
    eps: float = 1e-8
    weight_decay: float = 0.01
    clip_norm: float = 1.0

    def __post_init__(self):
        for name in ("steps", "context", "width", "heads", "hidden", "layers", "batch_size", "eval_every"):
            if type(getattr(self, name)) is not int or getattr(self, name) < 1:
                raise ValueError(f"{name} must be a positive integer")
        for name in ("seed", "shuffle_seed"):
            if type(getattr(self, name)) is not int or not 0 <= getattr(self, name) < 2**63:
                raise ValueError(f"{name} must be an integer in [0, 2**63)")
        if self.width % self.heads:
            raise ValueError("width must be divisible by heads")
        for name in ("learning_rate", "eps", "clip_norm"):
            value = getattr(self, name)
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be finite and positive")
        if not math.isfinite(self.weight_decay) or self.weight_decay < 0:
            raise ValueError("weight_decay must be finite and nonnegative")
        if not all(math.isfinite(b) and 0 <= b < 1 for b in (self.beta1, self.beta2)):
            raise ValueError("Adam betas must be in [0, 1)")


def read_documents(path=DATA_PATH):
    documents = []
    seen = set()
    for line_no, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict) or set(row) != {"id", "split", "text"}:
            raise ValueError(f"data line {line_no}: expected id/split/text fields")
        if not isinstance(row["id"], str) or not row["id"] or row["id"] in seen:
            raise ValueError(f"data line {line_no}: empty, invalid or duplicate document id")
        if row["split"] not in ("train", "validation", "test"):
            raise ValueError(f"data line {line_no}: unknown split")
        if not isinstance(row["text"], str) or not row["text"]:
            raise ValueError(f"data line {line_no}: text must be a nonempty string")
        seen.add(row["id"])
        documents.append(row)
    if any(not any(row["split"] == split for row in documents)
           for split in ("train", "validation", "test")):
        raise ValueError("train, validation and test must each contain a document")
    return documents


def build_vocabulary(documents):
    characters = sorted({c for row in documents if row["split"] == "train" for c in row["text"]})
    if not characters:
        raise ValueError("training text is empty")
    return SPECIALS + characters


def encode(text, vocabulary, *, strict=False):
    lookup = {token: i for i, token in enumerate(vocabulary)}
    ids, unknown = [], []
    for position, character in enumerate(text):
        token = lookup.get(character, UNK)
        if token == UNK:
            unknown.append({"position": position, "character": character, "codepoint": f"U+{ord(character):04X}"})
        ids.append(token)
    if strict and unknown:
        item = unknown[0]
        raise ValueError(f"prefix character {item['character']!r} at position {item['position']} is not in the training vocabulary")
    return ids, unknown


def make_samples(documents, vocabulary, context):
    if type(context) is not int or context < 1:
        raise ValueError("context must be a positive integer")
    samples = {split: [] for split in ("train", "validation", "test")}
    unknowns = []
    for row in documents:
        ids, unknown = encode(row["text"], vocabulary)
        unknowns.extend({"document": row["id"], "split": row["split"], **item} for item in unknown)
        sequence = [BOS] + ids + [EOS]
        for offset in range(0, len(sequence) - 1, context):
            window = sequence[offset:offset + context + 1]
            samples[row["split"]].append({"document": row["id"], "offset": offset,
                                           "inputs": window[:-1], "targets": window[1:]})
    return samples, unknowns


def collate(samples):
    if not samples or any(not row["inputs"] or len(row["inputs"]) != len(row["targets"]) for row in samples):
        raise ValueError("batch must contain nonempty aligned input/target sequences")
    time_length = max(len(row["inputs"]) for row in samples)
    inputs = torch.full((len(samples), time_length), PAD, dtype=torch.long)
    targets = torch.full_like(inputs, IGNORE)
    for i, row in enumerate(samples):
        length = len(row["inputs"])
        inputs[i, :length] = torch.tensor(row["inputs"], dtype=torch.long)
        targets[i, :length] = torch.tensor(row["targets"], dtype=torch.long)
    return inputs, targets


class BatchStream:
    """A synchronous, in-process permutation stream; no worker/prefetch queue."""
    def __init__(self, size, batch_size, seed):
        self.size, self.batch_size = size, batch_size
        self.generator = torch.Generator(device="cpu").manual_seed(seed)
        self.order = torch.randperm(size, generator=self.generator).tolist()
        self.cursor, self.epoch = 0, 0

    def next_indices(self):
        if self.cursor == self.size:
            self.order = torch.randperm(self.size, generator=self.generator).tolist()
            self.cursor = 0
            self.epoch += 1
        end = min(self.cursor + self.batch_size, self.size)
        result = self.order[self.cursor:end]
        self.cursor = end
        return result

    def state_dict(self):
        return {"size": self.size, "batch_size": self.batch_size, "order": self.order.copy(),
                "cursor": self.cursor, "epoch": self.epoch, "rng": self.generator.get_state().clone()}

    def load_state_dict(self, state):
        if state["size"] != self.size or state["batch_size"] != self.batch_size:
            raise ValueError("sampler size/batch_size differs from current data/config")
        order = state["order"]
        if (not isinstance(order, list) or len(order) != self.size
                or any(type(i) is not int for i in order) or sorted(order) != list(range(self.size))):
            raise ValueError("sampler order must be a permutation of sample indices")
        if type(state["cursor"]) is not int or not 0 <= state["cursor"] <= self.size:
            raise ValueError("sampler cursor is outside the current permutation")
        if type(state["epoch"]) is not int or state["epoch"] < 0:
            raise ValueError("sampler epoch must be nonnegative")
        self.generator.set_state(state["rng"])
        self.order, self.cursor, self.epoch = order.copy(), state["cursor"], state["epoch"]


@contextmanager
def evaluation_mode(model):
    flags = [(module, module.training) for module in model.modules()]
    model.eval()
    try:
        with torch.no_grad():
            yield
    finally:
        for module, flag in flags:
            module.training = flag


def evaluate(model, samples, batch_size):
    totals, count, unknown = [], 0, 0
    with evaluation_mode(model):
        for start in range(0, len(samples), batch_size):
            inputs, targets = collate(samples[start:start + batch_size])
            logits = model(inputs)
            total = F.cross_entropy(logits.flatten(0, 1), targets.flatten(), ignore_index=IGNORE, reduction="sum")
            totals.append(float(total))
            count += int((targets != IGNORE).sum())
            unknown += int((targets == UNK).sum())
    if not count:
        raise ValueError("evaluation requires at least one valid target")
    total = math.fsum(totals)
    mean = total / count
    return {"nll_sum": total, "targets": count, "mean_nll": mean, "perplexity": math.exp(mean),
            "unknown_targets": unknown, "unknown_fraction": unknown / count}


def baselines(samples, vocabulary_size, *, include_test=True):
    counts = [0] * vocabulary_size
    for row in samples["train"]:
        for target in row["targets"]:
            counts[target] += 1
    denominator = sum(counts) + vocabulary_size
    probabilities = [(count + 1) / denominator for count in counts]
    results = {}
    for split, rows in samples.items():
        if split == "test" and not include_test:
            continue
        labels = [target for row in rows for target in row["targets"]]
        mean = math.fsum(-math.log(probabilities[target]) for target in labels) / len(labels)
        results[split] = {"targets": len(labels), "unigram_mean_nll": mean,
                          "unigram_perplexity": math.exp(mean), "uniform_mean_nll": math.log(vocabulary_size),
                          "uniform_perplexity": vocabulary_size}
    return {"additive_smoothing": 1, "training_counts": counts, "training_targets": sum(counts),
            "denominator": denominator, "probabilities": probabilities, "splits": results}


def generate(model, vocabulary, prefix="今天我", *, max_new_tokens=48, temperature=0.8, seed=991, greedy=False):
    if type(max_new_tokens) is not int or max_new_tokens < 0:
        raise ValueError("max_new_tokens must be a nonnegative integer")
    if not math.isfinite(temperature) or temperature <= 0:
        raise ValueError("temperature must be finite and positive")
    encoded, _ = encode(prefix, vocabulary, strict=True)
    history = [BOS] + encoded
    new_ids, cropped_steps = [], 0
    generator = torch.Generator(device="cpu").manual_seed(seed)
    with evaluation_mode(model):
        for _ in range(max_new_tokens):
            if len(history) > model.config.context:
                cropped_steps += 1
            # This discards old context and renumbers positions. It is not a KV cache.
            inputs = torch.tensor([history[-model.config.context:]], dtype=torch.long)
            logits = model(inputs)[0, -1].clone()
            logits[PAD] = logits[BOS] = -torch.inf
            if greedy:
                chosen = int(logits.argmax())
            else:
                chosen = int(torch.multinomial(torch.softmax(logits / temperature, dim=-1), 1, generator=generator))
            history.append(chosen)
            new_ids.append(chosen)
            if chosen == EOS:
                break
    text = prefix + "".join("〈未知〉" if i == UNK else vocabulary[i] for i in new_ids if i != EOS)
    return {"prefix": prefix, "text": text, "new_token_ids": new_ids, "stopped_on_eos": bool(new_ids and new_ids[-1] == EOS),
            "cropped_steps": cropped_steps, "max_new_tokens": max_new_tokens, "greedy": greedy,
            "temperature": None if greedy else temperature, "seed": seed, "forbidden_new_ids": [PAD, BOS]}


def equal_state(left, right):
    if isinstance(left, torch.Tensor):
        return isinstance(right, torch.Tensor) and left.dtype == right.dtype and left.shape == right.shape and torch.equal(left, right)
    if isinstance(left, dict):
        return isinstance(right, dict) and left.keys() == right.keys() and all(equal_state(left[k], right[k]) for k in left)
    if isinstance(left, (list, tuple)):
        return type(left) is type(right) and len(left) == len(right) and all(equal_state(a, b) for a, b in zip(left, right))
    return type(left) is type(right) and left == right


class Trainer:
    def __init__(self, config=TrainConfig(), data_path=DATA_PATH):
        self.config = config
        self.documents = read_documents(data_path)
        self.vocabulary = build_vocabulary(self.documents)
        self.samples, self.unknowns = make_samples(self.documents, self.vocabulary, config.context)
        self.identity = {"data_sha256": sha256(Path(data_path)), "vocabulary_sha256": canonical_hash(self.vocabulary),
                         "decoder_sha256": DECODER_SHA256, "trainer_sha256": sha256(Path(__file__))}
        random.seed(config.seed)
        decoder.configure_cpu(config.seed)
        self.model_config = decoder.Config(vocab_size=len(self.vocabulary), context=config.context,
                                           width=config.width, heads=config.heads, hidden=config.hidden, layers=config.layers)
        self.model = decoder.TinyDecoder(self.model_config)
        self.optimizer = torch.optim.AdamW(self.model.parameters(), lr=config.learning_rate,
                                          betas=(config.beta1, config.beta2), eps=config.eps,
                                          weight_decay=config.weight_decay, foreach=False)
        self.stream = BatchStream(len(self.samples["train"]), config.batch_size, config.shuffle_seed)
        self.step = 0
        self.history, self.evaluations = [], []
        self.best = None
        self.initial_generation = []

    def start(self):
        if self.evaluations or self.step:
            raise ValueError("start() is only for a fresh trainer")
        self.record_evaluation()
        self.initial_generation = self.generation_suite()

    def generation_suite(self):
        return [generate(self.model, self.vocabulary, greedy=greedy) for greedy in (True, False)]

    def record_evaluation(self):
        record = {"step": self.step,
                  "train": evaluate(self.model, self.samples["train"], self.config.batch_size),
                  "validation": evaluate(self.model, self.samples["validation"], self.config.batch_size)}
        self.evaluations.append(record)
        metric = record["validation"]["mean_nll"]
        if self.best is None or metric < self.best["validation_mean_nll"]:
            self.best = {"step": self.step, "validation_mean_nll": metric,
                         "model": copy.deepcopy(self.model.state_dict())}

    def train_step(self):
        if self.step >= self.config.steps:
            raise ValueError("requested an update beyond the fixed training budget")
        indices = self.stream.next_indices()
        rows = [self.samples["train"][i] for i in indices]
        inputs, targets = collate(rows)
        self.model.train()
        self.optimizer.zero_grad(set_to_none=True)
        logits = self.model(inputs)
        loss = decoder.language_loss(logits, targets)
        if not torch.isfinite(loss):
            raise ValueError("non-finite training loss")
        loss.backward()
        grad_norm = torch.nn.utils.clip_grad_norm_(self.model.parameters(), self.config.clip_norm, error_if_nonfinite=True)
        self.optimizer.step()
        self.optimizer.zero_grad(set_to_none=True)
        self.step += 1
        self.history.append({"step": self.step, "epoch": self.stream.epoch, "sample_indices": indices,
                             "batch_shape": list(inputs.shape), "valid_targets": int((targets != IGNORE).sum()),
                             "batch_mean_nll_before_update": float(loss.detach()),
                             "gradient_norm_before_clip": float(grad_norm),
                             "learning_rate": self.optimizer.param_groups[0]["lr"]})
        if self.step % self.config.eval_every == 0 or self.step == self.config.steps:
            self.record_evaluation()

    def train_until(self, step):
        if type(step) is not int or not self.step <= step <= self.config.steps:
            raise ValueError("until_step must be between the current step and the fixed total budget")
        while self.step < step:
            self.train_step()

    def checkpoint(self):
        if not self.evaluations:
            raise ValueError("call start before saving")
        if any(p.grad is not None for p in self.model.parameters()):
            raise ValueError("save only at the boundary after the update and gradient clearing")
        return copy.deepcopy({"schema": SCHEMA, "config": asdict(self.config), "model_config": asdict(self.model_config),
                              "identity": self.identity, "vocabulary": self.vocabulary, "step": self.step,
                              "model": self.model.state_dict(), "optimizer": self.optimizer.state_dict(),
                              "sampler": self.stream.state_dict(), "torch_rng": torch.get_rng_state(),
                              "python_rng": random.getstate(), "model_training": self.model.training,
                              "history": self.history, "evaluations": self.evaluations, "best": self.best,
                              "initial_generation": self.initial_generation})

    @classmethod
    def restore(cls, state, data_path=DATA_PATH):
        required = {"schema", "config", "model_config", "identity", "vocabulary", "step", "model", "optimizer", "sampler",
                    "torch_rng", "python_rng", "model_training", "history", "evaluations", "best", "initial_generation"}
        if not isinstance(state, dict) or not required <= state.keys() or state["schema"] != SCHEMA:
            raise ValueError("not a complete Lab30 training checkpoint (best-for-generation is not resumable)")
        state = copy.deepcopy(state)
        trainer = cls(TrainConfig(**state["config"]), data_path)
        if state["identity"] != trainer.identity or state["vocabulary"] != trainer.vocabulary:
            raise ValueError("checkpoint source/data/vocabulary hash differs from this experiment")
        if state["model_config"] != asdict(trainer.model_config):
            raise ValueError("checkpoint model configuration differs")
        if type(state["step"]) is not int or not 0 <= state["step"] <= trainer.config.steps:
            raise ValueError("checkpoint step is outside the training budget")
        if len(state["history"]) != state["step"] or [row["step"] for row in state["history"]] != list(range(1, state["step"] + 1)):
            raise ValueError("checkpoint history and step disagree")
        expected_eval_steps = [0] + [i for i in range(1, state["step"] + 1)
                                    if i % trainer.config.eval_every == 0 or i == trainer.config.steps]
        if [row["step"] for row in state["evaluations"]] != expected_eval_steps:
            raise ValueError("checkpoint evaluation schedule disagrees with configuration")
        best = min(state["evaluations"], key=lambda row: row["validation"]["mean_nll"])
        if state["best"]["step"] != best["step"] or state["best"]["validation_mean_nll"] != best["validation"]["mean_nll"]:
            raise ValueError("checkpoint best selection disagrees with recorded validation losses")
        trainer.model.load_state_dict(state["model"])
        trainer.optimizer.load_state_dict(state["optimizer"])
        trainer.stream.load_state_dict(state["sampler"])
        trainer.step, trainer.history = state["step"], state["history"]
        trainer.evaluations, trainer.best = state["evaluations"], state["best"]
        trainer.initial_generation = state["initial_generation"]
        trainer.model.train(state["model_training"])
        # Constructors initialize parameters; restore global RNG only AFTER them.
        torch.set_rng_state(state["torch_rng"])
        random.setstate(state["python_rng"])
        return trainer

    def report(self, include_test):
        baseline = baselines(self.samples, len(self.vocabulary), include_test=include_test)
        with torch.random.fork_rng(devices=[]):
            best_model = decoder.TinyDecoder(self.model_config)
        best_model.load_state_dict(self.best["model"])
        selected = {"step": self.best["step"], "validation_mean_nll": self.best["validation_mean_nll"],
                    "generation": [generate(best_model, self.vocabulary, greedy=g) for g in (True, False)]}
        if include_test:
            selected["test"] = evaluate(best_model, self.samples["test"], self.config.batch_size)
        parameter_count = sum(p.numel() for p in self.model.parameters())
        return {"schema": SCHEMA, "kind": "actual tiny CPU character-language-model training on authored notes",
                "environment": {"python": platform.python_version(), "torch": str(torch.__version__), "dtype": "float64",
                                "device": "cpu", "threads": torch.get_num_threads(), "deterministic_algorithms": True},
                "config": asdict(self.config), "model_config": asdict(self.model_config), "identity": self.identity,
                "vocabulary": self.vocabulary, "parameters": parameter_count,
                "raw_weight_gradient_two_moments_bytes": parameter_count * 8 * 4,
                "data": {split: {"documents": [row["id"] for row in self.documents if row["split"] == split],
                                  "samples": len(rows), "targets": sum(len(row["targets"]) for row in rows),
                                  "unknown_targets": sum(row["targets"].count(UNK) for row in rows)}
                         for split, rows in self.samples.items()},
                "unknown_characters": self.unknowns, "step": self.step, "history": self.history,
                "evaluations": self.evaluations, "baselines": baseline,
                "initial_generation": self.initial_generation, "selected": selected,
                "last_generation": self.generation_suite(), "test_evaluated": include_test,
                "trained_target_presentations": sum(row["valid_targets"] for row in self.history),
                "selection_rule": "earliest strictly lowest validation NLL among the scheduled evaluations, including step 0",
                "scope": "one authored split; UNK-mapped targets; crop-and-reset generation; no chat or general Chinese ability claim"}


def load_checkpoint(path):
    # weights_only is a restriction, not a promise that arbitrary files are safe.
    return torch.load(Path(path), map_location="cpu", weights_only=True)


def write_json(path, value):
    with Path(path).open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def save_run(destination, trainer, report, split_checkpoint=None):
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=False)
    write_json(destination / "report.json", report)
    write_json(destination / "vocabulary.json", trainer.vocabulary)
    for name, state in (("last.pt", trainer.checkpoint()),
                        ("best-for-generation.pt", {"schema": "lab30-inference-v1", "identity": trainer.identity,
                                                   "model_config": asdict(trainer.model_config), "vocabulary": trainer.vocabulary,
                                                   "step": trainer.best["step"], "model": trainer.best["model"]})):
        with (destination / name).open("xb") as stream:
            torch.save(state, stream)
    if split_checkpoint is not None:
        with (destination / "step-77.pt").open("xb") as stream:
            torch.save(split_checkpoint, stream)
    with (destination / "history.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(trainer.history[0]) if trainer.history else ["step"])
        writer.writeheader()
        writer.writerows(trainer.history)
    with (destination / "evaluation.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["step", "split", "nll_sum", "targets", "mean_nll", "perplexity", "unknown_targets", "unknown_fraction"])
        writer.writeheader()
        for row in trainer.evaluations:
            for split in ("train", "validation"):
                writer.writerow({"step": row["step"], "split": split, **row[split]})
    hashes = {p.name: sha256(p) for p in sorted(destination.iterdir()) if p.is_file()}
    write_json(destination / "sha256.json", hashes)


def run_audit(config=TrainConfig()):
    if config.steps < 78:
        raise ValueError("77+remaining audit requires at least 78 total steps")
    reference = Trainer(config)
    reference.start()
    reference.train_until(config.steps)
    continuous = reference.checkpoint()
    partial = Trainer(config)
    partial.start()
    partial.train_until(77)
    split = partial.checkpoint()
    # Round-trip through the exact serializer used by the file workflow.
    import io
    buffer = io.BytesIO()
    torch.save(split, buffer)
    buffer.seek(0)
    restored_state = torch.load(buffer, map_location="cpu", weights_only=True)
    resumed = Trainer.restore(restored_state)
    resumed.train_until(config.steps)
    resumed_state = resumed.checkpoint()
    checks = {name: equal_state(continuous[name], resumed_state[name]) for name in
              ("model", "optimizer", "sampler", "torch_rng", "python_rng", "history", "evaluations", "best", "initial_generation")}
    if not all(checks.values()):
        raise AssertionError(f"continuous/resume mismatch: {checks}")
    report = reference.report(include_test=True)
    report["resume_audit"] = {"split_step": 77, "remaining_updates": config.steps - 77,
                              "exact_comparisons": checks, "checkpoint_roundtrip": "torch.save/load(weights_only=True)"}
    return reference, report, split


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="new output directory; relative paths are relative to the invoking working directory")
    parser.add_argument("--until-step", type=int, default=200, help="absolute target step, within the fixed 200-step budget")
    parser.add_argument("--resume", type=Path, help="own/trusted Lab30 last.pt or step-77.pt")
    parser.add_argument("--audit-resume", action="store_true", help="compare continuous 200 with serialized 77+123")
    args = parser.parse_args()
    try:
        if args.output is not None and args.output.exists():
            raise ValueError("output directory already exists; choose a new path")
        if args.audit_resume and (args.resume is not None or args.until_step != 200):
            raise ValueError("--audit-resume uses the complete 200-step plan and cannot be combined with --resume/partial steps")
        started = time.perf_counter()
        split = None
        if args.audit_resume:
            trainer, report, split = run_audit()
        else:
            trainer = Trainer.restore(load_checkpoint(args.resume)) if args.resume else Trainer()
            if not args.resume:
                trainer.start()
            trainer.train_until(args.until_step)
            report = trainer.report(include_test=trainer.step == trainer.config.steps)
        report["elapsed_seconds_including_reporting"] = time.perf_counter() - started
        if args.output:
            save_run(args.output, trainer, report, split)
        print(json.dumps({"step": trainer.step, "vocabulary_size": len(trainer.vocabulary), "parameters": report["parameters"],
                          "last_evaluation": trainer.evaluations[-1], "selected_step": trainer.best["step"],
                          "test": report["selected"].get("test"), "resume_audit": report.get("resume_audit"),
                          "elapsed_seconds": report["elapsed_seconds_including_reporting"],
                          "output": str(args.output.resolve()) if args.output else None}, ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError, TypeError, RuntimeError) as exc:
        parser.exit(2, f"Lab30 error: {exc}\n")


if __name__ == "__main__":
    main()
