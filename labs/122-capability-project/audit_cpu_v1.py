"""Audit actual CPU runs and independently recompute selected target probabilities."""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import math
import shutil
import tempfile
import torch
from cpu_train_v1 import load_state, configure, plans, new_model, rows, verify_prepared, write_json, OrderStream
from cpu_model_v1 import base_weights, tensor_digest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def same(a, b):
    if isinstance(a, torch.Tensor):
        return isinstance(b, torch.Tensor) and a.shape == b.shape and a.dtype == b.dtype and torch.equal(a, b)
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, (tuple, list)):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def load_run(root, name, step=None):
    report = json.loads((root / name / "run.json").read_bytes())
    item = report["checkpoints"][-1] if step is None else next(r for r in report["checkpoints"] if r["step"] == step)
    path = root / name / item["path"]
    state = load_state(path, item["sha256"], report["identity"])
    return state, path, item["sha256"], report


def manual_forward(saved, ids):
    """Independent float64 decoder arithmetic, including unmerged low-rank paths."""
    s = {k: v.double() for k, v in saved["model"].items()}
    length = len(ids)
    def linear(x, name):
        if name + ".lora_A" in s:
            base = x @ s[name + ".base.weight"].T + s[name + ".base.bias"]
            return base + 2.0 * ((x @ s[name + ".lora_A"].T) @ s[name + ".lora_B"].T)
        return x @ s[name + ".weight"].T + s[name + ".bias"]
    def norm(x, name):
        mean = x.mean(-1, keepdim=True)
        var = ((x-mean)**2).mean(-1, keepdim=True)
        return (x-mean)/torch.sqrt(var+1e-5)*s[name+".weight"] + s[name+".bias"]
    x = s["tokens.weight"][ids] + s["positions.weight"][:length]
    for layer in range(2):
        p = f"blocks.{layer}."
        q, k, v = linear(norm(x, p+"norm_attention"), p+"qkv").chunk(3, -1)
        head_outputs = []
        for h in range(4):
            start, stop = 8*h, 8*(h+1)
            scores = q[:, start:stop] @ k[:, start:stop].T / math.sqrt(8)
            mask = torch.arange(length)[None, :] > torch.arange(length)[:, None]
            scores = scores.masked_fill(mask, -float("inf"))
            exps = torch.exp(scores-scores.max(-1, keepdim=True).values)
            head_outputs.append((exps/exps.sum(-1, keepdim=True)) @ v[:, start:stop])
        x = x + linear(torch.cat(head_outputs, -1), p+"attention_output")
        wide = linear(norm(x, p+"norm_ffn"), p+"expand")
        x = x + linear(.5*wide*(1+torch.erf(wide/math.sqrt(2))), p+"contract")
    return norm(x, "final_norm") @ s["tokens.weight"].T


def run(run_root, output):
    run_root, output = Path(run_root), Path(output)
    if output.exists():
        raise ValueError("audit output already exists")
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    plan, _ = plans()
    prepared = verify_prepared(HERE / "results/data-stage-v1/prepared")
    execution = json.loads((run_root / "report.json").read_bytes())
    assert execution["passed"] and execution["actual_optimizer_updates"] == 148
    names = ["base"] + [f"{method}-{seed}" for method in ["full", "lora"] for seed in plan["seeds"]]
    runs = {name: load_run(run_root, name) for name in names}
    prefix = load_run(run_root, "prefix")[0]
    resumed = load_run(run_root, "resumed")[0]
    first5 = load_run(run_root, "full-17081", 5)[0]
    first6 = load_run(run_root, "full-17081", 6)[0]
    resumed6 = load_run(run_root, "resumed", 6)[0]
    complete = runs["full-17081"][0]
    comparisons = {
        "prefix5_equals_continuous5": same(prefix, first5),
        "resumed6_equals_continuous6": same(resumed6, first6),
        "resumed12_equals_continuous12": same(resumed, complete),
    }
    samplers = []
    for state in [resumed, complete]:
        sampler = OrderStream(120, 0)
        sampler.restore(state["sampler"])
        samplers.append({"next_indexes": sampler.take(8), "state_after": sampler.state()})
    comparisons["next_batch_equal"] = same(*samplers)
    assert all(comparisons.values()), comparisons
    base = runs["base"][0]
    base_digest = tensor_digest(base["model"])
    properties = {}
    expected_samples, expected_targets = 0, 0
    for name in names + ["prefix", "resumed"]:
        state, _, _, report = runs[name] if name in runs else load_run(run_root, name)
        training = rows(prepared, "cpu-old-train" if name == "base" else "cpu-new-train")
        by_id = {r["id"]: r for r in training}
        stream = OrderStream(len(training), state["identity"]["seed"] + 100003)
        for entry in state["history"]:
            expected_ids = [training[i]["id"] for i in stream.take(8)]
            assert entry["row_ids"] == expected_ids
            count = sum(len(by_id[i]["answer"].encode()) + 1 for i in expected_ids)
            assert entry["targets"] == count
        assert same(stream.state(), state["sampler"])
        start = report["parent"]["step"] if report["parent"] else 0
        assert report["actual_optimizer_updates"] == state["step"]-start
        assert report["actual_target_presentations"] == sum(r["targets"] for r in state["history"][start:])
        expected_samples += 8*(state["step"]-start)
        expected_targets += report["actual_target_presentations"]
        if name == "base":
            continue
        canonical_base = {k.replace(".base.", "."): v for k, v in state["model"].items()
                          if not k.endswith((".lora_A", ".lora_B"))}
        unchanged = tensor_digest(canonical_base) == base_digest
        if name.startswith("lora"):
            assert unchanged and report["nonzero_B_entries"] > 0
            assert all(k.endswith((".lora_A", ".lora_B")) for k in report["trainable_names"])
        else:
            assert not unchanged
        properties[name] = {"trainable_parameters": report["trainable_parameters"], "base_unchanged": unchanged,
                            "optimizer_updates": report["actual_optimizer_updates"]}
    assert expected_samples == execution["sample_presentations"] == 1184
    assert expected_targets == execution["target_presentations"]
    output.mkdir(parents=True)
    # Bind the exact checkpoints before any new selected-position recomputation.
    write_json(output / "before-recompute.json", {
        "scope": "selected validation positions only; confirmation and greedy scoring still pending",
        "checkpoints": [{"run": name, "sha256": values[2]} for name, values in runs.items()],
        "logit_atol": 2e-5, "nll_atol": 2e-5,
    })
    original = {name: hashlib.sha256(values[1].read_bytes()).hexdigest() for name, values in runs.items()}
    numeric = []
    system = (prepared / "system.txt").read_bytes().decode().rstrip("\n")
    examples = [rows(prepared, "cpu-new-validation")[0], rows(prepared, "cpu-old-validation")[0]]
    for name, (state, _, _, _) in runs.items():
        model, _, _ = new_model(state["identity"], None if name == "base" else base)
        model.load_state_dict(state["model"])
        model.eval()
        for row in examples:
            prompt = (system + "\n\n" + row["user"] + "\nAnswer:").encode()
            answer = row["answer"].encode()
            complete_ids = [256, *prompt, *answer, 257]
            input_ids = complete_ids[:-1]
            with torch.no_grad():
                actual = model(torch.tensor([input_ids]))[0].double()
                independent = manual_forward(state, input_ids)
            logit_error = (actual-independent).abs().max().item()
            assert logit_error <= 2e-5, (name, row["id"], logit_error)
            values = []
            for offset, token in enumerate([*answer, 257]):
                numbers = independent[len(prompt)+offset].tolist()
                top = max(numbers)
                values.append(top + math.log(math.fsum(math.exp(v-top) for v in numbers)) - numbers[token])
            content_sum, eos_sum = math.fsum(values[:-1]), values[-1]
            family = "new" if row["task"] == "sum" else "old"
            recorded = next(r for r in state["validation"][-1]["sets"][family]["examples"] if r["id"] == row["id"])
            content_error = abs(content_sum-recorded["content_nll_sum"])
            eos_error = abs(eos_sum-recorded["eos_nll_sum"])
            assert max(content_error, eos_error) <= 2e-5, (name, row["id"], content_error, eos_error)
            numeric.append({"run": name, "row_id": row["id"], "max_logit_error": logit_error,
                            "content_nll_sum_error": content_error, "eos_nll_error": eos_error,
                            "targets": len(values)})
    # Re-signed corrupt trusted copies exercise internal state guards separately from the hash check.
    failures = []
    def rejected(label, operation):
        try:
            operation()
        except ValueError as error:
            failures.append({"case": label, "error": str(error)})
        else:
            raise AssertionError("corrupt checkpoint accepted: " + label)
    first_path = load_run(run_root, "prefix")[1]
    rejected("external SHA", lambda: load_state(first_path, "0"*64, prefix["identity"]))
    wrong = copy.deepcopy(prefix["identity"]); wrong["seed"] += 1
    rejected("identity seed", lambda: load_state(first_path, hashlib.sha256(first_path.read_bytes()).hexdigest(), wrong))
    temp_parent = Path(tempfile.gettempdir()).resolve()
    temp = Path(tempfile.mkdtemp(prefix="lab122-state-audit-")).resolve()
    assert temp.parent == temp_parent
    try:
        for label in ["missing optimizer", "count", "sampler cursor", "empty moments", "nonfinite model", "validation timeline", "weight only"]:
            damaged = copy.deepcopy(prefix)
            if label == "missing optimizer":
                del damaged["optimizer"]
            elif label == "count":
                damaged["target_presentations"] += 1
            elif label == "sampler cursor":
                damaged["sampler"]["cursor"] = 121
            elif label == "empty moments":
                damaged["optimizer"]["state"] = {}
            elif label == "nonfinite model":
                damaged["model"]["tokens.weight"][0, 0] = float("nan")
            elif label == "validation timeline":
                damaged["validation"] = []
            else:
                damaged = {"model": damaged["model"]}
            path = temp / (label.replace(" ", "-") + ".pt")
            torch.save(damaged, path)
            rejected(label, lambda: load_state(path, hashlib.sha256(path.read_bytes()).hexdigest(), prefix["identity"]))
    finally:
        assert temp.resolve() == temp and temp.parent == temp_parent and temp.name.startswith("lab122-state-audit-")
        assert not temp.is_symlink()
        shutil.rmtree(temp)
    assert not temp.exists()
    assert original == {name: hashlib.sha256(values[1].read_bytes()).hexdigest() for name, values in runs.items()}
    result = {
        "passed": True, "resume": comparisons, "properties": properties, "independent_numeric": numeric,
        "state_refusals": failures, "actual_optimizer_updates": 148, "actual_sample_presentations": expected_samples,
        "actual_target_presentations": expected_targets, "source_checkpoints_unchanged": True,
        "temporary_cleanup_verified": True, "independent_scope": "float64 arithmetic with torch tensors, no production model forward for reference; 14 selected validation examples, not full-generation independence",
        "generation_scoring": "pending", "public_model_execution": False,
    }
    write_json(output / "audit.json", result)
    return {"passed": True, "resume_equal": True, "numeric_examples": len(numeric), "refusals": len(failures),
            "targets": expected_targets, "max_logit_error": max(r["max_logit_error"] for r in numeric)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.runs, args.output)))
