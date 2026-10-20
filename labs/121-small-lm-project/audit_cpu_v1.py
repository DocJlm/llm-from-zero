"""Check the original local CPU attempts and independently recompute saved logits."""
from pathlib import Path
import argparse
import copy
import json
import math
import shutil
import tempfile
import torch
from model_v1 import Decoder
from prepare_v1 import load
from train_v1 import (
    sha, checkpoint_load, evaluate, baseline_scores, documents, read_stream,
    sample_batch, run, write_json, verify_prepared,
)


def equal(a, b):
    if isinstance(a, torch.Tensor):
        return isinstance(b, torch.Tensor) and a.dtype == b.dtype and a.shape == b.shape and torch.equal(a, b)
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(equal(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    return a == b


def manual_logits(state, ids, heads):
    """Float64 tensor arithmetic from saved weights; no model/Block/functional forward."""
    s = {key: value.double() for key, value in state.items()}
    def linear(x, name):
        return x @ s[name+".weight"].T + s[name+".bias"]
    def norm(x, name):
        mean = x.mean(dim=-1, keepdim=True)
        variance = ((x-mean)**2).mean(dim=-1, keepdim=True)
        return (x-mean)/torch.sqrt(variance+1e-5)*s[name+".weight"]+s[name+".bias"]
    length = len(ids)
    x = s["tokens.weight"][ids] + s["positions.weight"][:length]
    blocks = sorted({key.split(".")[1] for key in s if key.startswith("blocks.")}, key=int)
    for i in blocks:
        prefix = "blocks."+i+"."
        q, k, v = linear(norm(x, prefix+"norm_attention"), prefix+"qkv").chunk(3, dim=-1)
        width = x.shape[-1]
        attended = []
        for h in range(heads):
            start, stop = h*width//heads, (h+1)*width//heads
            rows = []
            for t in range(length):
                score = (q[t, start:stop] @ k[:t+1, start:stop].T) / math.sqrt(width//heads)
                probabilities = torch.exp(score-score.max())
                probabilities = probabilities/probabilities.sum()
                rows.append(probabilities @ v[:t+1, start:stop])
            attended.append(torch.stack(rows))
        x = x + linear(torch.cat(attended, dim=-1), prefix+"attention_output")
        expanded = linear(norm(x, prefix+"norm_ffn"), prefix+"expand")
        activated = .5*expanded*(1+torch.erf(expanded/math.sqrt(2)))
        x = x + linear(activated, prefix+"contract")
    return norm(x, "final_norm") @ s["tokens.weight"].T


def final_state(run_dir):
    report = load((run_dir/"run.json").read_bytes())
    entry = report["checkpoints"][-1]
    path = run_dir/entry["file"]
    return report, path, entry["sha256"], checkpoint_load(path, entry["sha256"], report["identity"])


def audit(prepared, expected_manifest_sha, continuous, prefix, resumed, dedup, output):
    output = Path(output)
    if output.exists():
        raise ValueError("audit output already exists")
    torch.set_num_threads(1)
    prepared = verify_prepared(prepared, expected_manifest_sha)
    runs = [final_state(Path(p)) for p in [continuous, prefix, resumed, dedup]]
    full, first, restored, other = [value[3] for value in runs]
    assert full["completed_updates"] == restored["completed_updates"] == other["completed_updates"] == 12
    assert first["completed_updates"] == 5
    keys = ["identity", "model", "optimizer", "completed_updates", "target_presentations",
            "history", "validation", "torch_rng", "python_rng", "sampler_rng"]
    comparison = {key: equal(full[key], restored[key]) for key in keys}
    assert all(comparison.values()), comparison
    for state in [full, first, restored, other]:
        for slot in state["optimizer"]["state"].values():
            assert int(slot["step"].item()) == state["completed_updates"]
            assert all(bool(torch.isfinite(v).all()) for v in slot.values() if isinstance(v, torch.Tensor))
    profile = full["identity"]["profile"]
    stream = read_stream(prepared, "retain", profile["context"])
    next_batches = []
    for state in [full, restored]:
        g = torch.Generator()
        g.set_state(state["sampler_rng"])
        next_batches.append(sample_batch(stream, profile, g))
    assert equal(next_batches[0], next_batches[1])
    # Freeze all checkpoint identities in the audit before opening engineering test scores.
    frozen = [{"run": str(Path(p).resolve()), "checkpoint_sha256": value[2]}
              for p, value in zip([continuous, prefix, resumed, dedup], runs, strict=True)]
    output.mkdir(parents=True, exist_ok=False)
    write_json(output/"before-scoring.json", {"checkpoints": frozen, "comparison": comparison, "scientific_test": False})
    refusals = []
    def reject(label, operation):
        try:
            operation()
        except ValueError as e:
            refusals.append({"case": label, "error": str(e)})
        else:
            raise AssertionError("expected refusal: "+label)
    for key, bad in [("prepared_manifest_sha256", "0"*64), ("condition", "dedup"), ("seed", 18), ("sources", {})]:
        wrong = copy.deepcopy(first["identity"])
        wrong[key] = bad
        reject("resume identity "+key, lambda: checkpoint_load(runs[1][1], runs[1][2], wrong))
    reject("checkpoint hash", lambda: checkpoint_load(runs[1][1], "0"*64, first["identity"]))
    with tempfile.TemporaryDirectory(prefix="small-lm-resume-audit-") as td:
        td = Path(td)
        weights = td/"weights.pt"
        torch.save(first["model"], weights)
        reject("weights are not full state", lambda: checkpoint_load(weights, sha(weights.read_bytes()), first["identity"]))
        backwards = td/"backwards"
        reject("backwards update", lambda: run(prepared, expected_manifest_sha, backwards, stop_after=4,
                                              resume=runs[1][1], resume_sha=runs[1][2]))
        assert not backwards.exists()
        reject("existing output", lambda: run(prepared, expected_manifest_sha, Path(continuous)))
        bad_prepared = td/"bad-prepared"
        shutil.copytree(prepared, bad_prepared)
        with (bad_prepared/"train-retain.u16").open("ab") as f:
            f.write(b"\x00\x00")
        reject("changed prepared member", lambda: verify_prepared(bad_prepared, expected_manifest_sha))
    # A reference forward from raw saved parameters checks the implemented model.
    model = Decoder(profile)
    model.load_state_dict(full["model"])
    model.eval()
    doc = documents(prepared, "validation")[0]
    ids = [256, *doc["text"].encode("utf-8")[:7]]
    with torch.no_grad():
        actual = model(torch.tensor([ids]))[0].double()
        reference = manual_logits(full["model"], ids, profile["heads"])
    difference = (actual-reference).abs().max().item()
    assert difference < 2e-6, difference
    labels = [*doc["text"].encode("utf-8")[:8]]
    manual_nll = []
    for row, target in zip(reference.tolist(), labels, strict=True):
        maximum = max(row)
        manual_nll.append(maximum+math.log(math.fsum(math.exp(v-maximum) for v in row))-row[target])
    actual_nll = -torch.log_softmax(actual, dim=-1)[range(len(labels)), labels]
    nll_difference = max(abs(a-b) for a, b in zip(manual_nll, actual_nll.tolist(), strict=True))
    assert nll_difference < 2e-6
    scores = {}
    for name, state in [("retain", full), ("dedup", other)]:
        model.load_state_dict(state["model"])
        scores[name] = {role: evaluate(model, documents(prepared, role), profile["context"])
                        for role in ["validation", "test"]}
    baselines = {role: baseline_scores(documents(prepared, "train-dedup"), documents(prepared, role))
                 for role in ["validation", "test"]}
    assert baselines["test"]["estimator"]["denominator"] == 3102
    assert all(score["bytes"] == (765 if role == "validation" else 747) and score["eos"] == 4
               for result in scores.values() for role, score in result.items())
    for _, path, digest, _ in runs:
        assert sha(path.read_bytes()) == digest
    report = {"passed": True, "scope": "original fixture CPU engineering; no scientific held-out claim",
              "state_comparisons": comparison, "next_window_starts": next_batches[0][2],
              "refusals": refusals, "logits_reference_max_abs_diff": difference,
              "reference_byte_nll_max_abs_diff": nll_difference,
              "independent_reference_scope": "first eight positions of one validation document; all decoder layers, float64 arithmetic from raw saved weights and scalar logsumexp",
              "scores": scores, "baselines": baselines, "checkpoint_identities": frozen,
              "checkpoints_unchanged": True, "GPU_checked": False, "research_seeds_executed": False,
              "energy_and_currency_cost": None}
    write_json(output/"audit.json", report)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ["prepared", "continuous", "prefix", "resumed", "dedup", "output"]:
        p.add_argument("--"+name, type=Path, required=True)
    p.add_argument("--expected-manifest-sha256", required=True)
    a = p.parse_args()
    r = audit(a.prepared, a.expected_manifest_sha256, a.continuous, a.prefix, a.resumed, a.dedup, a.output)
    print(json.dumps({"passed": r["passed"], "refusals": len(r["refusals"]), "logits_max_abs_diff": r["logits_reference_max_abs_diff"]}))


if __name__ == "__main__":
    main()
