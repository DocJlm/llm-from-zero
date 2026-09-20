"""Run original Kimi Linear arithmetic. No model weights or upstream imports."""

import argparse
import hashlib
import json
import math
import platform
from pathlib import Path

import torch

from kda_memory import cache_budget, chunked, core_flops, demo_inputs, reconstruction_step, recurrent


def run(chunk_size=4):
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    t = lambda x: torch.tensor(x, dtype=torch.float64)
    args = demo_inputs()
    sequential, state = recurrent(*args)
    block, block_state = chunked(*args, chunk_size=chunk_size)
    q, k, v, alpha, beta, initial = args

    # An exact write replaces the old association instead of repeatedly adding it.
    initial_two = t([[2, 1], [4, 2]])
    key_a, target_a = t([1, 0]), t([5, 0])
    _, write_once = recurrent(key_a[None], key_a[None], target_a[None], t([[1, 1]]), t([1]), initial_two)
    _, write_twice = recurrent(key_a[None], key_a[None], target_a[None], t([[1, 1]]), t([1]), write_once)
    additive_twice = initial_two + 2 * torch.outer(key_a, target_a)

    # A third non-independent key may overwrite earlier associations.
    collision_before = t([[1], [2]])
    key_c = t([1, 1]) / math.sqrt(2)
    _, collision_after = recurrent(key_c[None], key_c[None], t([[10]]), t([[1, 1]]), t([1]), collision_before)

    s0, key, target = t([[1, 2], [3, 4]]), t([1, 1]) / math.sqrt(2), t([2, -1])
    gate, rate = t([.5, .8]), t(.6)
    fast_state, gradient, before_loss, after_loss = reconstruction_step(s0, key, target, gate, rate)
    projection = torch.eye(2, dtype=torch.float64) - rate * torch.outer(key, key)
    wrong_order = torch.diag(gate) @ projection @ s0 + rate * torch.outer(key, target)

    first, carry = recurrent(*(x[:3] for x in args[:5]), initial)
    rest, resumed = recurrent(*(x[3:] for x in args[:5]), carry)
    changed_v = v.clone()
    changed_v[3:] += t([5, -7, 11])
    changed, _ = chunked(q, k, changed_v, alpha, beta, initial, chunk_size=chunk_size)
    extreme_log = t([-1000, -1001])
    unstable = extreme_log.exp()[1] / extreme_log.exp()[0]

    report = {
        "scope": "Explicit small-matrix memory arithmetic, not a trained language model or FLA/GPU benchmark.",
        "runtime": {"python": platform.python_version(), "torch": torch.__version__, "dtype": "float64", "device": "cpu", "threads": 1},
        "shape": {"T": 6, "dk": 2, "dv": 3, "chunk_size": chunk_size, "query_scale": 1 / math.sqrt(2)},
        "inputs": dict(zip(["q", "k", "v", "alpha", "beta", "initial_state"], [x.tolist() for x in args])),
        "association": {"initial": initial_two.tolist(), "write_once": write_once.tolist(), "write_twice": write_twice.tolist(), "naive_add_twice": additive_twice.tolist(),
                        "colliding_keys_old_associations": collision_before[:, 0].tolist(), "colliding_keys_after_third_write": collision_after[:, 0].tolist(), "third_key_prediction": float(key_c @ collision_after[:, 0])},
        "fast_state_update": {"state_before_decay": s0.tolist(), "key": key.tolist(), "value": target.tolist(), "alpha": gate.tolist(), "beta": float(rate), "autograd_gradient": gradient.tolist(), "new_state": fast_state.tolist(), "loss_before": before_loss, "loss_after": after_loss,
                              "wrong_order_state": wrong_order.tolist(), "noncommuting_state_max_error": float((fast_state - wrong_order).abs().max())},
        "sequence": {"outputs": sequential.tolist(), "final_state": state.tolist(), "UT_output_max_error": float((block - sequential).abs().max()), "UT_state_max_error": float((block_state - state).abs().max()), "resumed_output_max_error": float((torch.cat((first, rest)) - sequential).abs().max()), "resumed_state_max_error": float((resumed - state).abs().max()), "future_change_past_output_error": float((changed[:3] - sequential[:3]).abs().max()), "future_change_later_output_difference": float((changed[3:] - sequential[3:]).abs().max())},
        "numerical_boundary": {"naive_cumulative_ratio_is_nan": bool(torch.isnan(unstable)), "log_difference_ratio": float((extreme_log[1] - extreme_log[0]).exp()), "production_kernel_tested": False},
        "resources": {"assumptions": "4 layers: 3 KDA x 16 heads x 128 x 128 x float32; 1 MLA x 512 two-byte cache elements/token; batch1; illustrative, not released config.", "excluded": ["weights", "convolution cache", "temporary buffers", "allocator and replication overhead"], "rows": [cache_budget(x) for x in [128, 4096, 1_048_576]], "core_only_at_T496": core_flops(496), "algebraic_crossing_is_not_speed_crossing": True},
        "code_sha256": {name: hashlib.sha256((Path(__file__).parent / name).read_bytes()).hexdigest() for name in ["kda_memory.py", "run_lab.py", "check_examples.py"]},
    }
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chunk-size", type=int, default=4)
    parser.add_argument("--out", type=Path, help="New directory to create; existing directories are refused.")
    options = parser.parse_args()
    result = run(options.chunk_size)
    content = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if options.out is None:
        print(content, end="")
    else:
        options.out.mkdir(parents=True, exist_ok=False)
        (options.out / "report.json").write_text(content, encoding="utf-8")
        print(f"Wrote {options.out / 'report.json'}")
