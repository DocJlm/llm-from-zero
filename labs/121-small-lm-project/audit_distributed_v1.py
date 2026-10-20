"""Audit saved two-rank CPU Gloo checks; no new optimization."""
from pathlib import Path
import argparse
import copy
import json
import torch
from audit_cpu_v1 import equal
from train_v1 import sha, write_json, read_stream, sample_batch
from train_distributed_v1 import tensor_digest, resolve_profile


def audit(root, prepared, output):
    root, prepared, output = Path(root), Path(prepared), Path(output)
    if output.exists():
        raise ValueError("audit output already exists")
    saved, reports, identities = {}, {}, []
    for name in ["continuous", "prefix", "resumed"]:
        report = json.loads((root/name/"run.json").read_bytes())
        entry = report["checkpoints"][-1]
        path = root/name/entry["file"]
        assert sha(path.read_bytes()) == entry["sha256"]
        state = torch.load(path, map_location="cpu", weights_only=True)
        assert state["completed_updates"] == (2 if name == "prefix" else 4)
        assert len(state["ranks"]) == 2
        for row in state["ranks"]:
            assert row["model_digest"] == tensor_digest(state["model"])
            assert row["optimizer_digest"] == tensor_digest(state["optimizer"])
        for slot in state["optimizer"]["state"].values():
            assert int(slot["step"]) == state["completed_updates"]
            assert all(bool(torch.isfinite(v).all()) for v in slot.values() if isinstance(v, torch.Tensor))
        saved[name], reports[name] = state, report
        identities.append({"run": name, "checkpoint_sha256": entry["sha256"]})
    full, resumed = saved["continuous"], saved["resumed"]
    keys = ["identity", "model", "optimizer", "completed_updates", "target_presentations", "history", "validation", "ranks"]
    comparisons = {key: equal(full[key], resumed[key]) for key in keys}
    assert all(comparisons.values()), comparisons
    next_starts = []
    profile = full["identity"]["profile"]
    stream = read_stream(prepared, "retain", profile["context"])
    for rank in range(2):
        batches = []
        for state in [full, resumed]:
            g = torch.Generator()
            g.set_state(state["ranks"][rank]["sampler_rng"])
            batches.append(sample_batch(stream, profile, g))
        assert equal(*batches)
        next_starts.append(batches[0][2])
    assert not torch.equal(full["ranks"][0]["sampler_rng"], full["ranks"][1]["sampler_rng"])
    gradients = {}
    for name in ["continuous", "prefix"]:
        report = json.loads((root/name/"first-gradient-reference.json").read_bytes())
        assert report["passed"] and report["global_targets"] == 64
        gradients[name] = max(report["per_parameter_max_abs"].values())
    assert [reports[n]["new_updates"] for n in ["continuous", "prefix", "resumed"]] == [4, 2, 2]
    assert sum(r["new_target_presentations"] for r in reports.values()) == 512
    result = {"passed": True, "scope": "two-rank CPU Gloo engineering; not CUDA/NCCL evidence",
              "state_comparisons": comparisons, "next_starts_by_rank": next_starts,
              "rank_sampler_states_distinct": True, "first_gradient_max_abs": gradients,
              "new_updates": 8, "new_target_presentations": 512, "checkpoint_identities": identities,
              "GPU_executed": False, "public_research_scored": False}
    write_json(output, result)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--prepared", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    print(json.dumps(audit(args.root, args.prepared, args.output)))
