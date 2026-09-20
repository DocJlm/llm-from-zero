"""Lab53: two-layer low-rank updates and CPU NF4/DQ mechanisms.

Default writes nothing. This never downloads a model or imports upstream PEFT/bnb.
"""
import argparse
import copy
import hashlib
import json
import math
import platform
from pathlib import Path

import torch
import quantization as quant
import scalar_oracle as oracle

HERE = Path(__file__).resolve().parent
DTYPE = torch.float64
BASE = ("W1", "b1", "W2", "b2")
ADAPTER = ("A1", "B1", "A2", "B2")
ALL = oracle.KEYS
SHAPES = {"X": (6, 4), "W1": (4, 4), "b1": (4,), "A1": (1, 4), "B1": (4, 1),
          "W2": (3, 4), "b2": (3,), "A2": (2, 4), "B2": (3, 2)}
TARGETS = ["first_projection", "output_projection"]

def fixture():
    return json.loads((HERE / "fixture.json").read_text(encoding="utf-8"))

def values(f, mode="initial"):
    return {k: ([row for group in f["X"] for row in group] if k == "X"
                else copy.deepcopy(f[k + "_" + mode] if k.startswith("B") else f[k])) for k in ALL}

def tensors(state, trainable=()):
    result = {k: torch.tensor(v, dtype=DTYPE, requires_grad=k in trainable) for k, v in state.items()}
    for k, expected in SHAPES.items():
        if k not in result or tuple(result[k].shape) != expected or not bool(torch.isfinite(result[k]).all()):
            raise ValueError(f"{k}: expected finite shape {expected}")
    return result

def scales(f):
    return [f["alpha1"] / f["rank1"], f["alpha2"] / f["rank2"]]

def labels(f):
    out = [x for row in f["labels"] for x in row]
    valid = [x for row in f["valid"] for x in row]
    if len(out) != 6 or any(type(v) is not int or (v != -100 and not 0 <= v < 3) for v in out):
        raise ValueError("labels must be six integers: 0..2 or -100")
    if any(type(v) is not bool for v in valid) or valid != [x != -100 for x in out]:
        raise ValueError("valid mask must exactly match labels != -100")
    if not any(valid):
        raise ValueError("no valid targets")
    return out

def forward(state, scale, masks=None, include_adapter=True):
    x = state["X"]
    m1, m2 = (torch.ones_like(x), torch.ones_like(x)) if masks is None else masks
    z = x @ state["W1"].T + state["b1"]
    if include_adapter:
        z = z + scale[0] * (((x * m1) @ state["A1"].T) @ state["B1"].T)
    h = z.relu()
    out = h @ state["W2"].T + state["b2"]
    if include_adapter:
        out = out + scale[1] * (((h * m2) @ state["A2"].T) @ state["B2"].T)
    return out, z

def loss_sum(out, target):
    if out.ndim != 2 or out.shape[1] != 3 or out.shape[0] != len(target) or not bool(torch.isfinite(out).all()):
        raise ValueError("finite logits must have shape [rows,3] matching labels")
    if any(type(t) is not int or (t != -100 and not 0 <= t < 3) for t in target):
        raise ValueError("labels must be integers 0..2 or -100")
    index = torch.tensor([i for i, t in enumerate(target) if t != -100], dtype=torch.int64)
    if not index.numel():
        raise ValueError("no valid targets")
    y = torch.tensor([target[i] for i in index.tolist()], dtype=torch.int64)
    z = out[index]
    return (torch.logsumexp(z, dim=1) - z[torch.arange(y.numel()), y]).sum(), y.numel()

def grad_run(state, target, scale, keys=ALL, masks=None):
    ts = tensors(state, keys)
    ms = None if masks is None else [torch.tensor(m, dtype=DTYPE) for m in masks]
    out, pre = forward(ts, scale, ms)
    total, count = loss_sum(out, target)
    loss = total / count
    loss.backward()
    return {"loss": loss.item(), "logits": out.detach().tolist(), "preactivation": pre.detach().tolist(),
            "gradients": {k: ts[k].grad.tolist() for k in keys}}

def compare_dicts(left, right, keys):
    best = {"max_abs": 0.0, "coordinate": None}
    for key in keys:
        for ix in oracle.coordinates(left[key]):
            error = abs(oracle.item(left[key], ix) - oracle.item(right[key], ix))
            if error > best["max_abs"]:
                best = {"max_abs": error, "coordinate": [key, list(ix)]}
    return best

def gradient_case(state, target, scale, keys=ALL, masks=None):
    actual = grad_run(state, target, scale, keys, masks)
    scalar = oracle.network(state, target, scale, masks, backward=True)
    numerical = oracle.difference(state, target, scale, keys, masks)
    margin = min(abs(x) for row in actual["preactivation"] for x in row)
    if margin <= 1e-4:
        raise AssertionError(f"design ReLU margin failed: {margin}")
    analytic = compare_dicts(actual["gradients"], scalar["gradients"], keys)
    finite = compare_dicts(actual["gradients"], numerical, keys)
    assert analytic["max_abs"] < 1e-12 and finite["max_abs"] < 1e-7
    logit_error = max(abs(a - b) for ra, rb in zip(actual["logits"], scalar["logits"], strict=True)
                      for a, b in zip(ra, rb, strict=True))
    assert logit_error < 1e-12 and abs(actual["loss"] - scalar["loss"]) < 1e-12
    return {**actual, "coordinate_count": sum(len(list(oracle.coordinates(state[k]))) for k in keys),
            "relu_margin": margin, "scalar_forward_max_abs": logit_error,
            "analytic_error": analytic, "finite_difference_error": finite, "finite_differences": numerical}

def snapshot(state):
    return {k: v.detach().tolist() for k, v in state.items()}

def step(state, target, scale, full=False, lr=0.05):
    allowed = BASE if full else ADAPTER
    ts = tensors(state, allowed)
    before = snapshot(ts)
    out, _ = forward(ts, scale, include_adapter=not full)
    total, count = loss_sum(out, target)
    (total / count).backward()
    gradients = {k: ts[k].grad.tolist() for k in allowed}
    with torch.no_grad():
        for k in allowed:
            ts[k].sub_(lr * ts[k].grad)
    after = snapshot(ts)
    later, _ = forward(ts, scale, include_adapter=not full)
    total_after, _ = loss_sum(later, target)
    return {"allowed": list(allowed), "trainable_parameters": sum(ts[k].numel() for k in allowed),
            "before": before, "gradients": gradients, "after": after,
            "changed_arrays": [k for k in ALL if before[k] != after[k]],
            "none_gradients": [k for k in ALL if ts[k].grad is None],
            "loss_before": (total / count).item(), "loss_after": (total_after / count).item()}

def microbatch(state, target, scale):
    all_grad = grad_run(state, target, scale)["gradients"]
    results = {}
    for method in ("target_weighted", "wrong_mean_of_means"):
        ts = tensors(state, ALL)
        value = 0.0
        for start, end in ((0, 3), (3, 6)):
            local = {**ts, "X": ts["X"][start:end]}
            out, _ = forward(local, scale)
            total, count = loss_sum(out, target[start:end])
            contribution = total / 5 if method == "target_weighted" else total / count / 2
            value += contribution.item(); contribution.backward()
        g = {k: ts[k].grad.tolist() for k in ALL}
        results[method] = {"loss": value, "gradients": g, "gradient_error": compare_dicts(g, all_grad, ALL)}
    return results

def base_hash(state):
    raw = json.dumps({k: state[k] for k in BASE}, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest()

def merged(state, scale):
    ts = tensors(state)
    out = copy.deepcopy(state)
    for n, s in ((1, scale[0]), (2, scale[1])):
        out[f"W{n}"] = (ts[f"W{n}"] + s * ts[f"B{n}"] @ ts[f"A{n}"]).tolist()
    return out

def artifact(state, scale, mode, f):
    result = {"format": "lab53-model-v1", "mode": mode, "base_sha256": base_hash(state),
              "targets": TARGETS, "ranks": [1, 2], "alphas": [2, 3], "scales": scale,
              "bias": "frozen", "dtype": "float64"}
    if mode == "adapter_only":
        result["state"] = {k: state[k] for k in ADAPTER}
    elif mode == "unmerged":
        result["state"] = {k: state[k] for k in BASE + ADAPTER}
    elif mode == "merged_deployment":
        m = merged(state, scale)
        result["state"] = {k: m[k] for k in BASE}
    else:
        raise ValueError("unknown artifact mode")
    return result

def restore(record, base, *, adding_adapter=False):
    if record.get("format") != "lab53-model-v1" or record.get("targets") != TARGETS:
        raise ValueError("unsupported artifact/targets")
    if record.get("ranks") != [1, 2] or record.get("alphas") != [2, 3] or record.get("scales") != [2.0, 1.5]:
        raise ValueError("rank/alpha/scale mismatch")
    if record.get("dtype") != "float64" or record.get("bias") != "frozen":
        raise ValueError("dtype/bias mismatch")
    mode = record["mode"]
    if mode == "merged_deployment" and adding_adapter:
        raise ValueError("cannot add an adapter to a merged deployment")
    if record["base_sha256"] != base_hash(base):
        raise ValueError("base SHA mismatch")
    result = copy.deepcopy(base)
    expected = ADAPTER if mode == "adapter_only" else BASE + ADAPTER if mode == "unmerged" else BASE if mode == "merged_deployment" else ()
    if not expected or set(record["state"]) != set(expected):
        raise ValueError("state fields do not match mode")
    result.update(copy.deepcopy(record["state"]))
    if mode == "merged_deployment":
        result["B1"] = [[0.0] for _ in range(4)]
        result["B2"] = [[0.0, 0.0] for _ in range(3)]
    tensors(result)
    return result

def memory_budget(f):
    cfg = f["budget_model"]
    d, hidden, rank = cfg["d_model"], cfg["d_ff"], cfg["rank"]
    one = [("q", d, d), ("k", d, d), ("v", d, d), ("o", d, d),
           ("gate", hidden, d), ("up", hidden, d), ("down", d, hidden)]
    rows = []
    for layer in range(cfg["layers"]):
        for name, out, inp in one:
            n = out * inp; n1 = math.ceil(n / 64); n2 = math.ceil(n1 / 256)
            rows.append({"target": f"layers.{layer}.{name}", "shape": [out, inp], "parameters": n,
                         "adapter_parameters": rank * (out + inp), "packed_bytes": math.ceil(n / 2),
                         "first_scales": n1, "second_scales": n2, "dq_scale_bytes": n1 + 4 * n2 + 4})
    nq = sum(r["parameters"] for r in rows); na = sum(r["adapter_parameters"] for r in rows)
    nf = 2 * cfg["vocab"] * d + cfg["rms_norm_vectors"] * d
    qbytes = sum(r["packed_bytes"] + r["dq_scale_bytes"] for r in rows)
    return {"config": cfg, "matrices": rows, "quantized_parameters": nq, "floating_parameters": nf,
            "adapter_parameters": na, "quantized_base_bytes": qbytes, "floating_base_bytes": 2 * nf,
            "adapter_weight_bytes": 2 * na, "adapter_gradient_bytes": 2 * na, "adam_state_bytes": 8 * na,
            "static_core_bytes": qbytes + 2 * nf + 12 * na, "shared_codebook_bytes": 1088,
            "peak_memory_bytes": None, "effective_target_count": 1024}

def target_plan(module_shapes, targets, rank):
    if type(rank) is not int or rank <= 0 or not targets or len(set(targets)) != len(targets):
        raise ValueError("positive integer rank and unique nonempty targets required")
    if any(name not in module_shapes for name in targets):
        raise ValueError("a requested target has no exact match")
    result = []
    for name in targets:
        shape = module_shapes[name]
        if len(shape) != 2 or any(type(d) is not int or d <= 0 for d in shape):
            raise ValueError("target shape must be [out,in] positive integers")
        result.append({"name": name, "shape": list(shape), "rank": rank, "parameters": rank * sum(shape)})
    return result

def fused_qv_delta():
    # One adapter per selected four-row slice, no update to middle K rows.
    A = torch.tensor([[.25, -.5, .125, .25]], dtype=DTYPE)
    Bq = torch.tensor([[1.], [2.], [3.], [4.]], dtype=DTYPE) / 32
    Bv = torch.tensor([[-1.], [1.], [-2.], [2.]], dtype=DTYPE) / 32
    return torch.cat((Bq @ A, torch.zeros((4, 4), dtype=DTYPE), Bv @ A)).tolist()

def quant_fixture(f, real=False):
    spec = f["double_quantization"]["real_block_case" if real else "hand_case"]
    if real:
        count = spec["count"]
        data = [((1 / 8 + (b % 19) / 32 + b / 4096) * spec["pattern"][i % 16])
                for b in range(math.ceil(count / 64)) for i in range(min(64, count - 64 * b))]
        block, second = 64, 256
    else:
        data = [s * x for s in spec["scales"] for x in spec["weight_pattern"]]
        block = second = 4
    table = f["nf4"]["codes"]
    plain = quant.quantize(data, table, block)
    dq = quant.quantize(data, table, block, True, second)
    a, b = quant.dequantize(plain), quant.dequantize(dq)
    oc, os = oracle.quantize(data, table, block)
    od = oracle.double_quantize(os, second)
    expected = oracle.dequantize(oc, od["restored"], table, block)
    independent_error = max(abs(x - y) for x, y in zip(expected, b.tolist(), strict=True))
    assert plain["packed"] == oracle.packed(oc) == dq["packed"]
    assert independent_error < 1e-12
    return {"original": data, "nf4": plain, "dq": dq, "nf4_decoded": a.tolist(), "dq_decoded": b.tolist(),
            "error": quant.error_decomposition(data, a, b), "oracle_max_abs": independent_error,
            "scale_count": len(os), "second_scale_count": len(od["second_scales"]),
            "negative_restored_scales": int((quant.restored_scales(dq) < 0).sum().item())}

def source_hashes():
    names = ["adaptation.py", "quantization.py", "scalar_oracle.py", "fixture.json", "requirements.txt", "sources.json"]
    return {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in names}

def build_report():
    torch.set_num_threads(1)
    f = fixture(); y = labels(f); s = scales(f)
    zero, nonzero = values(f), values(f, "diagnostic")
    gen = torch.Generator(device="cpu").manual_seed(f["dropout_seed"])
    masks = [(torch.rand((6, 4), generator=gen, dtype=DTYPE) >= .25).to(DTYPE).div(.75).tolist() for _ in range(2)]
    rng_state = gen.get_state()
    next_mask = torch.rand((6, 4), generator=gen, dtype=DTYPE)
    restored_gen = torch.Generator(device="cpu"); restored_gen.set_state(rng_state)
    assert torch.equal(next_mask, torch.rand((6, 4), generator=restored_gen, dtype=DTYPE))
    grad_cases = {"zero_B": gradient_case(zero, y, s), "nonzero_B": gradient_case(nonzero, y, s),
                  "fixed_dropout": gradient_case(nonzero, y, s, masks=masks)}
    doublezero = copy.deepcopy(zero)
    for k in ADAPTER:
        doublezero[k] = oracle.zeros(doublezero[k])
    stuck = grad_run(doublezero, y, s, ADAPTER)
    scan = []
    for scale in (.5, 1., 2.):
        run = step(zero, y, [scale, s[1]])
        before = torch.tensor(run["before"]["W1"], dtype=DTYPE)
        after = merged(run["after"], [scale, s[1]])
        scan.append({"scale1": scale, "loss": run["loss_before"], "B1_gradient": run["gradients"]["B1"],
                     "delta_W1": (torch.tensor(after["W1"], dtype=DTYPE) - before).tolist()})
    # Quantized bases are constants; the four continuous adapter arrays still differentiate.
    quant_network, qstates = {}, {}
    for double in (False, True):
        name = "nf4_dq" if double else "nf4"
        st = copy.deepcopy(nonzero); records = {}
        for k in ("W1", "W2"):
            records[k] = quant.quantize(st[k], f["nf4"]["codes"], double=double)
            st[k] = quant.dequantize(records[k]).tolist()
        quant_network[name] = gradient_case(st, y, s, ("X",) + ADAPTER)
        qstates[name] = records
    merged_state = merged(nonzero, s)
    eval_logits = grad_cases["nonzero_B"]["logits"]
    merged_logits = forward(tensors(merged_state), s, include_adapter=False)[0].tolist()
    eval_difference = max(abs(x-yv) for a,b in zip(eval_logits, merged_logits, strict=True) for x,yv in zip(a,b,strict=True))
    dropout_difference = max(abs(x-yv) for a,b in zip(grad_cases["fixed_dropout"]["logits"], merged_logits, strict=True)
                             for x,yv in zip(a,b,strict=True))
    records = {mode: artifact(nonzero, s, mode, f) for mode in ("adapter_only", "unmerged", "merged_deployment")}
    reconstruction = {}
    for mode, record in records.items():
        rebuilt = restore(json.loads(json.dumps(record)), zero)
        actual = forward(tensors(rebuilt), s)[0]
        reconstruction[mode] = (actual - torch.tensor(eval_logits, dtype=DTYPE)).abs().max().item()
    # Requantize the merged decoded base; also show the different original-base comparison.
    baseline = copy.deepcopy(nonzero)
    for k in ("W1", "W2"):
        baseline[k] = quant.dequantize(qstates["nf4"][k]).tolist()
    decoded_merged = merged(baseline, s)
    requantized, original_quantized = copy.deepcopy(decoded_merged), merged(nonzero, s)
    matrix_differences = {}
    for k in ("W1", "W2"):
        direct = torch.tensor(decoded_merged[k], dtype=DTYPE)
        requantized[k] = quant.dequantize(quant.quantize(direct, f["nf4"]["codes"])).tolist()
        original_quantized[k] = quant.dequantize(quant.quantize(original_quantized[k], f["nf4"]["codes"])).tolist()
        matrix_differences[k] = {"requantize_decoded_merged": (direct - torch.tensor(requantized[k], dtype=DTYPE)).abs().max().item(),
                                 "quantize_original_merged": (direct - torch.tensor(original_quantized[k], dtype=DTYPE)).abs().max().item()}
    baseline_logits = forward(tensors(baseline), s)[0]
    qmerge = {"matrix_max_abs": matrix_differences}
    for name, state in (("requantize_decoded_merged", requantized), ("quantize_original_merged", original_quantized)):
        out = forward(tensors(state), s, include_adapter=False)[0]
        qmerge[name + "_logit_max_abs"] = (out - baseline_logits).abs().max().item()
    return {"schema": "lab53-report-v1", "environment": {"python": platform.python_version(), "torch": torch.__version__,
            "dtype": "float64", "device": "cpu", "threads": 1}, "sources": source_hashes(), "fixture": f,
            "scope": "Original fixed-feature network mechanisms; no LM training, PEFT/bnb execution, GPU measurements or model quality evaluation",
            "gradient_cases": grad_cases, "double_zero_gradients": stuck["gradients"], "scale_scan": scan,
            "steps": {"full": step(zero, y, s, True), "lora": step(zero, y, s)}, "microbatch": microbatch(nonzero, y, s),
            "dropout": {"seed": 5301, "masks": masks, "generator_state": rng_state.tolist(), "next_random": next_mask.tolist(),
                        "restored_next_equal": True},
            "merge": {"eval_max_abs": eval_difference, "fixed_dropout_max_abs": dropout_difference},
            "artifacts": records, "reconstruction_max_abs": reconstruction,
            "quantized_network": quant_network, "quantized_state": qstates,
            "quantization_hand": quant_fixture(f), "quantization_real_blocks": quant_fixture(f, True),
            "quantized_merge": qmerge, "memory": memory_budget(f),
            "targets": {"main": TARGETS,
                        "fused_qv": target_plan({"Q_slice": [4, 4], "V_slice": [4, 4]}, ["Q_slice", "V_slice"], 1),
                        "fused_delta": fused_qv_delta(),
                        "gqa": target_plan({"Q": [8, 8], "K": [4, 8], "V": [4, 8], "O": [8, 8]}, ["Q", "K", "V", "O"], 2)}}

def save_report(report, directory):
    directory.mkdir(parents=True, exist_ok=False)
    try:
        with (directory / "report.json").open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False); handle.write("\n")
    except Exception:
        # Preserve failed output for diagnosis rather than deleting it automatically.
        raise

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    if args.output_dir is not None and args.output_dir.exists():
        parser.error("output directory already exists; choose a new path")
    report = build_report()
    if args.output_dir is None:
        print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    else:
        save_report(report, args.output_dir)
        print(args.output_dir.resolve() / "report.json")

if __name__ == "__main__":
    main()
