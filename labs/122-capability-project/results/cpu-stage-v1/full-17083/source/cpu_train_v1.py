"""Bounded CPU base/adaptation training with full-state resume and target accounting."""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import math
import platform
import sys
import time
import torch
from torch.nn import functional as F
from task_v1 import PAD, EOS, cpu_example, load_json, require
from cpu_model_v1 import Decoder, adapt, base_weights, tensor_digest, SOURCE

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE_FILES = ["cpu_train_v1.py", "cpu_model_v1.py", "task_v1.py", "contract-v1.json",
                "cpu-contract-v1.json", "source-lock-v1.json"]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, value):
    with Path(path).open("xb") as f:
        f.write((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode())


def plans():
    return load_json((HERE / "contract-v1.json").read_bytes())["cpu"], load_json((HERE / "cpu-contract-v1.json").read_bytes())


def verify_prepared(path):
    path = Path(path).resolve()
    _, execution = plans()
    manifest = (path / "manifest.json").read_bytes()
    require(sha(manifest) == execution["prepared_manifest_sha256"], "prepared manifest identity")
    record = load_json(manifest)
    names = [r["path"] for r in record["files"]]
    require(len(names) == len(set(names)), "duplicate manifest member")
    require({p.name for p in path.iterdir()} == set(names) | {"manifest.json"}, "prepared inventory")
    for row in record["files"]:
        require(Path(row["path"]).name == row["path"], "prepared relative name")
        file = path / row["path"]
        require(not file.is_symlink(), "prepared symlink")
        data = file.read_bytes()
        require(sha(data) == row["sha256"] and len(data) == row["bytes"], "prepared member identity")
    return path


def rows(prepared, role):
    allowed = [f"cpu-{family}-{split}" for family in ["new", "old"] for split in ["train", "validation", "confirmation"]]
    require(role in allowed, "data role")
    return [load_json(line) for line in (prepared / (role + ".jsonl")).read_bytes().splitlines()]


def batch(rows_to_encode):
    encoded = [cpu_example(row) for row in rows_to_encode]
    width = max(len(e["input_ids"]) for e in encoded)
    x = torch.full((len(encoded), width), PAD, dtype=torch.long)
    labels = torch.full_like(x, -100)
    for i, item in enumerate(encoded):
        length = len(item["input_ids"])
        x[i, :length] = torch.tensor(item["input_ids"])
        labels[i, :length] = torch.tensor(item["labels"])
    count = int((labels != -100).sum())
    require(count == sum(e["supervised_targets"] for e in encoded), "batch target accounting")
    return x, labels, count


class OrderStream:
    def __init__(self, size, seed):
        require(type(size) is int and size > 0, "sampler size")
        self.size = size
        self.generator = torch.Generator(device="cpu").manual_seed(seed)
        self.order, self.cursor, self.epochs = [], 0, 0

    def take(self, count):
        require(type(count) is int and count > 0, "batch size")
        result = []
        while len(result) < count:
            if self.cursor == len(self.order):
                self.order = torch.randperm(self.size, generator=self.generator).tolist()
                self.cursor = 0
                self.epochs += 1
            n = min(count-len(result), len(self.order)-self.cursor)
            result.extend(self.order[self.cursor:self.cursor+n])
            self.cursor += n
        return result

    def state(self):
        return {"size": self.size, "order": self.order.copy(), "cursor": self.cursor,
                "epochs": self.epochs, "rng": self.generator.get_state().clone()}

    def restore(self, state):
        require(state["size"] == self.size, "sampler dataset size")
        require(type(state["cursor"]) is int and type(state["epochs"]) is int, "sampler counter types")
        require((state["epochs"] == 0 and state["order"] == [] and state["cursor"] == 0)
                or (state["epochs"] > 0 and all(type(i) is int for i in state["order"])
                    and sorted(state["order"]) == list(range(self.size))
                    and 0 <= state["cursor"] <= self.size), "sampler permutation/cursor")
        self.order, self.cursor, self.epochs = state["order"].copy(), state["cursor"], state["epochs"]
        self.generator.set_state(state["rng"].clone())


@torch.no_grad()
def evaluate(model, examples, batch_size=8):
    old_mode = model.training
    model.eval()
    records = []
    try:
        for start in range(0, len(examples), batch_size):
            subset = examples[start:start+batch_size]
            x, y, _ = batch(subset)
            logits = model(x).double()
            require(bool(torch.isfinite(logits).all()), "nonfinite evaluation logits")
            values = -F.log_softmax(logits, dim=-1).gather(-1, y.clamp_min(0).unsqueeze(-1)).squeeze(-1)
            for i, row in enumerate(subset):
                content = (y[i] >= 0) & (y[i] < 256)
                eos = y[i] == EOS
                require(int(content.sum()) == len(row["answer"].encode()) and int(eos.sum()) == 1, "evaluation counts")
                records.append({"id": row["id"], "task": row["task"], "case": row["case"],
                                "content_nll_sum": values[i][content].sum().item(),
                                "content_targets": int(content.sum()),
                                "eos_nll_sum": values[i][eos].sum().item(), "eos_targets": 1})
    finally:
        model.train(old_mode)
    content_sum = math.fsum(r["content_nll_sum"] for r in records)
    end_sum = math.fsum(r["eos_nll_sum"] for r in records)
    content_count = sum(r["content_targets"] for r in records)
    return {"content_nll_sum": content_sum, "content_targets": content_count,
            "content_mean_nll": content_sum/content_count, "eos_nll_sum": end_sum,
            "eos_targets": len(records), "eos_mean_nll": end_sum/len(records),
            "mean_nll": (content_sum+end_sum)/(content_count+len(records)), "examples": records}


def configure(method, seed, base_sha):
    plan, execution = plans()
    require(method in ["base", "full", "lora"], "method")
    require(seed == plan["base_seed"] if method == "base" else seed in plan["seeds"], "seed outside fixed plan")
    require((method == "base" and base_sha is None) or (method != "base" and type(base_sha) is str and len(base_sha) == 64),
            "base identity required only for adaptation")
    return {"schema": "lab122-cpu-identity-v1", "method": method, "seed": seed, "base_sha256": base_sha,
            "cpu_plan": plan, "execution": execution,
            "sources": {name: sha((HERE / name).read_bytes()) for name in SOURCE_FILES},
            "original_decoder_sha256": sha(SOURCE.read_bytes()), "python": platform.python_version(),
            "torch": str(torch.__version__), "device": "cpu", "dtype": "float32", "threads": 1}


def validate_state(state, identity):
    require(type(state) is dict and state.get("schema") == "lab122-cpu-full-state-v1", "full training state required")
    require(state.get("identity") == identity, "resume code/data/config/environment identity")
    required = {"model", "optimizer", "step", "history", "validation", "sampler", "torch_rng",
                "sample_presentations", "target_presentations"}
    require(required.issubset(state), "incomplete checkpoint")
    step = state["step"]
    budget = identity["cpu_plan"]["base_old_task_updates"] if identity["method"] == "base" else identity["cpu_plan"]["adaptation_updates"]
    require(type(step) is int and 0 <= step <= budget, "checkpoint step")
    require(type(state["history"]) is list and len(state["history"]) == step, "checkpoint history")
    require([r["step"] for r in state["history"]] == list(range(1, step+1)), "history order")
    require(state["sample_presentations"] == step*8 and
            state["target_presentations"] == sum(r["targets"] for r in state["history"]), "checkpoint counters")
    size = 48 if identity["method"] == "base" else 120
    sampler = OrderStream(size, 0)
    sampler.restore(state["sampler"])
    require(sampler.epochs == ((step*8-1)//size+1 if step else 0)
            and sampler.cursor == ((step*8-1)%size+1 if step else 0), "sampler consumed count")
    observe = identity["execution"]["base_validation_steps"] if identity["method"] == "base" else identity["execution"]["adaptation_validation_steps"]
    require([row["step"] for row in state["validation"]] == [s for s in observe if s <= step], "validation timeline")
    require(all(type(t) is torch.Tensor and t.dtype == torch.float32 and bool(torch.isfinite(t).all())
                for t in state["model"].values()), "checkpoint model finite float32")
    require(all(math.isfinite(r[k]) for r in state["history"] for k in ["loss", "grad_norm"]), "history nonfinite")
    parameter_slots = 16 if identity["method"] == "lora" else 28
    require(len(state["optimizer"]["state"]) == (parameter_slots if step else 0), "optimizer missing moments")
    require(len(state["optimizer"]["param_groups"]) == 1
            and state["optimizer"]["param_groups"][0]["params"] == list(range(parameter_slots)), "optimizer parameter order")
    for slot in state["optimizer"]["state"].values():
        require(set(slot) == {"step", "exp_avg", "exp_avg_sq"}, "optimizer moment fields")
        require(int(slot["step"].item()) == step, "optimizer step")
        require(all(bool(torch.isfinite(v).all()) for v in slot.values() if isinstance(v, torch.Tensor)), "optimizer nonfinite")
    return state


def load_state(path, expected_sha, identity=None):
    data = Path(path).read_bytes()
    require(type(expected_sha) is str and sha(data) == expected_sha, "checkpoint SHA mismatch")
    state = torch.load(Path(path), map_location="cpu", weights_only=True)
    return validate_state(state, identity if identity is not None else state.get("identity"))


def new_model(identity, base_state=None):
    torch.manual_seed(identity["seed"])
    model = Decoder(identity["cpu_plan"]["model"]).float()
    require(sum(p.numel() for p in model.parameters()) == 50144, "base parameter count")
    if base_state is not None:
        require(base_state["identity"]["method"] == "base" and base_state["step"] == 64, "completed common base required")
        model.load_state_dict(base_state["model"], strict=True)
    unadapted = base_weights(model)
    modules = []
    if identity["method"] == "lora":
        probe = torch.tensor([[256, 65, 66, 67]], dtype=torch.long)
        with torch.no_grad():
            initial = model(probe).clone()
        modules = adapt(model, identity["cpu_plan"]["lora"],
                        identity["seed"] + identity["execution"]["lora_init_seed_offset"])
        with torch.no_grad():
            require(torch.equal(initial, model(probe)), "zero-B initial function mismatch")
        require(tensor_digest(unadapted) == tensor_digest(base_weights(model)), "base changed on adapter construction")
    return model, unadapted, modules


def optimizer_for(model, identity):
    config = identity["execution"]["optimizer"]
    method = identity["method"]
    lr = (identity["execution"]["base_learning_rate"] if method == "base"
          else identity["cpu_plan"][method + "_lr"])
    return torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=lr,
                            betas=tuple(config["betas"]), eps=config["eps"],
                            weight_decay=config["weight_decay"], foreach=False, fused=False)


def run(prepared, output, method, seed, base=None, base_sha=None, until=None, resume=None, resume_sha=None):
    output = Path(output)
    require(not output.exists(), "output already exists")
    require(bool(base) == bool(base_sha) and bool(resume) == bool(resume_sha), "path requires external SHA")
    prepared = verify_prepared(prepared)
    identity = configure(method, seed, base_sha)
    plan, execution = identity["cpu_plan"], identity["execution"]
    budget = plan["base_old_task_updates"] if method == "base" else plan["adaptation_updates"]
    target = budget if until is None else until
    require(type(target) is int and 0 < target <= budget, "requested step outside fixed budget")
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    base_checkpoint = None
    if base is not None:
        base_checkpoint = load_state(base, base_sha, configure("base", plan["base_seed"], None))
    model, original_weights, modules = new_model(identity, base_checkpoint)
    optimizer = optimizer_for(model, identity)
    training = rows(prepared, "cpu-old-train" if method == "base" else "cpu-new-train")
    validation = {family: rows(prepared, "cpu-" + family + "-validation") for family in ["new", "old"]}
    sampler = OrderStream(len(training), seed + execution["shuffle_seed_offset"])
    history, measurements, completed, target_presentations = [], [], 0, 0
    parent = None
    if resume:
        state = load_state(resume, resume_sha, identity)
        completed = state["step"]
        model.load_state_dict(state["model"], strict=True)
        optimizer.load_state_dict(copy.deepcopy(state["optimizer"]))
        sampler.restore(state["sampler"])
        torch.set_rng_state(state["torch_rng"].clone())
        history, measurements = copy.deepcopy(state["history"]), copy.deepcopy(state["validation"])
        target_presentations = state["target_presentations"]
        parent = {"sha256": resume_sha, "step": completed}
    require(target > completed, "resume must advance completed updates")
    trainable_names = [name for name, p in model.named_parameters() if p.requires_grad]
    expected_count = 4096 if method == "lora" else 50144
    require(sum(p.numel() for p in model.parameters() if p.requires_grad) == expected_count, "trainable count")
    output.mkdir(parents=True)
    write_json(output / "identity.json", identity)
    (output / "source").mkdir()
    for name in SOURCE_FILES:
        (output / "source" / name).write_bytes((HERE / name).read_bytes())
    (output / "source" / "original-model-v1.py").write_bytes(SOURCE.read_bytes())
    observe = execution["base_validation_steps"] if method == "base" else execution["adaptation_validation_steps"]
    save_steps = {target}
    if method == "base":
        save_steps |= set(execution["base_checkpoint_steps"])
    elif method == "full" and seed == plan["seeds"][0]:
        save_steps |= set(execution["first_full_seed_extra_checkpoints"])
    checkpoints = []
    actual_updates = 0
    started = time.perf_counter()

    def measure(step):
        measurements.append({"step": step, "sets": {key: evaluate(model, values) for key, values in validation.items()}})

    def save(step):
        state = {"schema": "lab122-cpu-full-state-v1", "identity": identity, "model": model.state_dict(),
                 "optimizer": optimizer.state_dict(), "step": step, "history": history,
                 "validation": measurements, "sampler": sampler.state(), "torch_rng": torch.get_rng_state(),
                 "sample_presentations": step*8, "target_presentations": target_presentations}
        validate_state(state, identity)
        path = output / f"step-{step:03}.pt"
        torch.save(state, path)
        checkpoints.append({"path": path.name, "step": step, "bytes": path.stat().st_size, "sha256": sha(path.read_bytes())})

    try:
        if completed == 0:
            measure(0)
            if 0 in save_steps:
                save(0)
        model.train()
        for step in range(completed+1, target+1):
            indexes = sampler.take(8)
            chosen = [training[i] for i in indexes]
            x, y, count = batch(chosen)
            optimizer.zero_grad(set_to_none=True)
            loss = F.cross_entropy(model(x).reshape(-1, 259), y.reshape(-1), reduction="sum", ignore_index=-100) / count
            require(bool(torch.isfinite(loss)), "nonfinite training loss")
            loss.backward()
            norm = torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad], 1.0,
                                                  error_if_nonfinite=True, foreach=False)
            optimizer.step()
            actual_updates += 1
            target_presentations += count
            require(all(bool(torch.isfinite(p).all()) for p in model.parameters()), "nonfinite updated parameter")
            if method == "lora":
                require(tensor_digest(base_weights(model)) == tensor_digest(original_weights), "frozen base changed")
            history.append({"step": step, "row_ids": [r["id"] for r in chosen], "targets": count,
                            "loss": loss.item(), "grad_norm": float(norm)})
            if step in observe:
                measure(step)
            if step in save_steps:
                save(step)
            with (output / "events.jsonl").open("ab") as stream:
                stream.write((json.dumps({"step": step, "actual_updates_in_process": actual_updates,
                                          "target_presentations_cumulative": target_presentations}) + "\n").encode())
        changed = tensor_digest(base_weights(model)) != tensor_digest(original_weights)
        report = {"passed": True, "identity": identity, "parent": parent, "step": target,
                  "actual_optimizer_updates": actual_updates,
                  "actual_sample_presentations": actual_updates*8,
                  "actual_target_presentations": sum(r["targets"] for r in history[completed:]),
                  "seconds_including_validation_and_saves": time.perf_counter()-started,
                  "trainable_parameters": expected_count, "trainable_names": trainable_names,
                  "lora_modules": modules, "base_weights_changed": changed, "checkpoints": checkpoints,
                  "history": history, "validation": measurements,
                  "new_stage_not_resume_of_base": method != "base"}
        if method == "lora":
            report["nonzero_B_entries"] = sum(int(torch.count_nonzero(p)) for name, p in model.named_parameters() if name.endswith(".lora_B"))
            require(report["nonzero_B_entries"] > 0 and not changed, "adapter did not update or changed base")
        else:
            require(changed, "no parameter change")
        write_json(output / "run.json", report)
        return {"output": str(output), "step": target, "actual_updates": actual_updates,
                "seconds": report["seconds_including_validation_and_saves"], "checkpoint": checkpoints[-1]}
    except Exception as error:
        write_json(output / "failure.json", {"error": repr(error), "actual_optimizer_updates": actual_updates,
                   "completed_history_steps": len(history), "seconds": time.perf_counter()-started})
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--method", choices=["base", "full", "lora"], required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--base")
    parser.add_argument("--base-sha")
    parser.add_argument("--until", type=int)
    parser.add_argument("--resume")
    parser.add_argument("--resume-sha")
    args = parser.parse_args()
    print(json.dumps(run(args.prepared, args.output, args.method, args.seed,
                         args.base, args.base_sha, args.until, args.resume, args.resume_sha)))
