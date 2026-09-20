"""Original CPU mechanisms, not a language model or a production kernel."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
DTYPE = torch.float64


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_fixture():
    return json.loads((HERE / "fixture.json").read_text(encoding="utf-8"))


def as_tensor(value):
    return torch.tensor(value, dtype=DTYPE)


def inputs(fixture, mode="linear", mapping="positive", gradients=False):
    names = ["q", "k", "v"]
    values = [as_tensor(fixture[n]) for n in ["Q", "K", "V"]]
    if mode == "linear" and mapping == "elu_plus_one":
        values[0] -= 2
        values[1] -= 2
    if mode == "kda":
        values[0] -= 1.5
        values[1] -= 1.5
        values[2] /= 3
        names += ["beta", "logalpha", "initial"]
        values += [as_tensor(fixture[n]) for n in ["beta", "logalpha", "initial_S"]]
    if gradients:
        values = [v.requires_grad_() for v in values]
    return dict(zip(names, values))


def validate(x, doc, valid, mode="linear"):
    q, k, v = x["q"], x["k"], x["v"]
    if q.ndim != 3 or q.shape != k.shape or v.ndim != 3 or v.shape[:2] != q.shape[:2]:
        raise ValueError("q/k must be [B,T,C], v [B,T,M], with matching B,T")
    B, T, C = q.shape
    if min(B, T, C, v.shape[-1]) < 1:
        raise ValueError("empty dimensions are not supported")
    if len(doc) != B or len(valid) != B or any(len(r) != T for r in doc + valid):
        raise ValueError("doc and valid must have shape [B,T]")
    for b in range(B):
        seen, current = set(), None
        for t in range(T):
            d, ok = doc[b][t], valid[b][t]
            if type(d) is not int or type(ok) is not bool or (d < 0 if ok else d != -1):
                raise ValueError("valid needs bool; valid doc>=0 integer, padding doc=-1")
            if ok and d != current:
                if d in seen:
                    raise ValueError("a document cannot reappear after a different document")
                seen.add(d)
                current = d
    for value in x.values():
        if value.device.type != "cpu" or value.dtype != DTYPE or not torch.isfinite(value).all():
            raise ValueError("this lab requires finite CPU float64 tensors")
    if mode == "kda":
        if x["beta"].shape != (B, T) or x["logalpha"].shape != (B, T, C):
            raise ValueError("beta [B,T], logalpha [B,T,C] required")
        if x["initial"].shape != (B, C, v.shape[-1]):
            raise ValueError("initial state must be [B,C,M]")
        if ((x["beta"] < 0) | (x["beta"] > 1)).any() or (x["logalpha"] > 0).any():
            raise ValueError("this fixture uses beta in [0,1], logalpha<=0")


def feature(x, mapping, valid=None):
    if valid is not None:
        mask = torch.tensor(valid, dtype=torch.bool)[..., None]
        x = torch.where(mask, x, torch.ones_like(x))
    if mapping == "positive":
        if (x <= 0).any():
            raise ValueError("positive features must be strictly positive")
        return x
    if mapping == "elu_plus_one":
        return torch.nn.functional.elu(x) + 1
    raise ValueError("unknown feature map")


def read_normalized(q, S, z, epsilon):
    if not math.isfinite(epsilon) or epsilon < 0:
        raise ValueError("epsilon must be finite and nonnegative")
    denominator = q @ z
    if not torch.isfinite(denominator) or denominator <= 0:
        raise ValueError("valid query has no positive finite key denominator")
    return (q @ S) / (denominator + epsilon)


def normalized_explicit(x, doc, valid, mapping="positive", epsilon=0.0):
    validate(x, doc, valid)
    q, k, v = feature(x["q"], mapping, valid), feature(x["k"], mapping, valid), x["v"]
    B, T, _ = q.shape
    outputs, finals, zs = [], [], []
    for b in range(B):
        rows = []
        for t in range(T):
            if not valid[b][t]:
                rows.append(v[b, t] * 0)
                continue
            ix = [j for j in range(t + 1) if valid[b][j] and doc[b][j] == doc[b][t]]
            weights = k[b, ix] @ q[b, t]
            denominator = weights.sum()
            if not torch.isfinite(denominator) or denominator <= 0:
                raise ValueError("valid query has no positive finite key denominator")
            if not math.isfinite(epsilon) or epsilon < 0:
                raise ValueError("epsilon must be finite and nonnegative")
            rows.append((weights @ v[b, ix]) / (denominator + epsilon))
        outputs.append(torch.stack(rows))
        times = [t for t in range(T) if valid[b][t]]
        ix = [j for j in times if doc[b][j] == doc[b][times[-1]]] if times else []
        finals.append(k[b, ix].T @ v[b, ix])
        zs.append(k[b, ix].sum(0))
    return torch.stack(outputs), torch.stack(finals), torch.stack(zs)


def new_state(x, mode):
    B, _, C = x["q"].shape
    M = x["v"].shape[-1]
    state = {"S": [x["initial"][b] if mode == "kda" else x["q"].new_zeros(C, M) for b in range(B)],
             "current_doc": [None] * B, "seen_doc_ids": [[] for _ in range(B)],
             "doc_valid_count": [0] * B, "cursor": 0}
    if mode == "linear":
        state["z"] = [x["q"].new_zeros(C) for _ in range(B)]
    return state


def prepare_doc(state, b, d, mode):
    if state["current_doc"][b] == d:
        return
    if d in state["seen_doc_ids"][b]:
        raise ValueError("document reentry")
    # KDA nonzero initial state belongs to first document only.
    if state["current_doc"][b] is not None:
        state["S"][b] = torch.zeros_like(state["S"][b])
        if mode == "linear":
            state["z"][b] = torch.zeros_like(state["z"][b])
    state["current_doc"][b] = d
    state["seen_doc_ids"][b].append(d)
    state["doc_valid_count"][b] = 0


def unit_vectors(q, k, valid=None):
    if valid is not None:
        mask = torch.tensor(valid, dtype=torch.bool)[..., None]
        q = torch.where(mask, q, torch.ones_like(q))
        k = torch.where(mask, k, torch.ones_like(k))
    qn, kn = q.norm(dim=-1, keepdim=True), k.norm(dim=-1, keepdim=True)
    if (qn <= 1e-12).any() or (kn <= 1e-12).any():
        raise ValueError("KDA requires nonzero q/k vectors")
    return q / qn / math.sqrt(q.shape[-1]), k / kn


def kda_step(q, k, v, beta, logalpha, S, method="error"):
    alpha = logalpha.exp()
    if method == "error":
        decayed = alpha[:, None] * S
        S = decayed + beta * k[:, None] * (v - k @ decayed)[None, :]
    elif method == "transition":
        A = (torch.eye(k.numel(), dtype=k.dtype) - beta * torch.outer(k, k)) @ torch.diag(alpha)
        S = A @ S + beta * torch.outer(k, v)
    else:
        raise ValueError("unknown step method")
    return q @ S, S


def kda_ut(q, k, v, beta, logalpha, initial):
    """Small mild-decay segment only; not a stable production long-context kernel."""
    L = q.shape[0]
    gamma = logalpha.cumsum(0).exp()
    if (gamma == 0).any():
        raise ValueError("UT Gamma underflow: use a numerically stable implementation")
    plus, minus = gamma * k, k / gamma
    lower = torch.eye(L, dtype=q.dtype) + torch.tril(beta[:, None] * (plus @ minus.T), diagonal=-1)
    transform = torch.linalg.solve_triangular(lower, torch.diag(beta), upper=False)
    w, u = transform @ plus, transform @ v
    errors = u - w @ initial
    output = (gamma * q) @ initial + torch.tril((gamma * q) @ minus.T) @ errors
    final = gamma[-1, :, None] * initial + ((gamma[-1] / gamma) * k).T @ errors
    return output, final


def stream(x, doc, valid, mode="linear", mapping="positive", epsilon=0.0,
           state=None, stop=None, method="error"):
    """Inputs are the full immutable sequence; state.cursor selects the next chunk."""
    validate(x, doc, valid, mode)
    B, T, _ = x["q"].shape
    state = new_state(x, mode) if state is None else state
    start = state["cursor"]
    stop = T if stop is None else stop
    if type(stop) is not int or not 0 <= start < stop <= T:
        raise ValueError("need cursor < stop <= T")
    if mode == "linear":
        q, k = feature(x["q"], mapping, valid), feature(x["k"], mapping, valid)
    else:
        q, k = unit_vectors(x["q"], x["k"], valid)
    rows = []
    for b in range(B):
        out = [x["v"][b, t] * 0 for t in range(start, stop)]
        t = start
        while t < stop:
            if not valid[b][t]:
                t += 1
                continue
            prepare_doc(state, b, doc[b][t], mode)
            if mode == "kda" and method == "ut":
                # A physical chunk may contain padding and multiple documents.
                end, ix = t, []
                while end < stop and (not valid[b][end] or doc[b][end] == doc[b][t]):
                    if valid[b][end]:
                        ix.append(end)
                    end += 1
                o, S = kda_ut(q[b, ix], k[b, ix], x["v"][b, ix], x["beta"][b, ix],
                              x["logalpha"][b, ix], state["S"][b])
                state["S"][b] = S
                state["doc_valid_count"][b] += len(ix)
                for j, pos in enumerate(ix):
                    out[pos - start] = o[j]
                t = end
                continue
            if mode == "linear":
                state["S"][b] = state["S"][b] + torch.outer(k[b, t], x["v"][b, t])
                state["z"][b] = state["z"][b] + k[b, t]
                out[t - start] = read_normalized(q[b, t], state["S"][b], state["z"][b], epsilon)
            else:
                out[t - start], state["S"][b] = kda_step(q[b, t], k[b, t], x["v"][b, t],
                    x["beta"][b, t], x["logalpha"][b, t], state["S"][b], method)
            state["doc_valid_count"][b] += 1
            t += 1
        rows.append(torch.stack(out))
    state["cursor"] = stop
    return torch.stack(rows), state


def chunked(x, fixture, mode="linear", mapping="positive", epsilon=0.0, method="error", chunks=None):
    chunks = [x["q"].shape[1]] if chunks is None else chunks
    if any(type(c) is not int or c <= 0 for c in chunks) or sum(chunks) != x["q"].shape[1]:
        raise ValueError("chunk plan must contain positive integers summing to T")
    outputs, state, end = [], None, 0
    for length in chunks:
        end += length
        o, state = stream(x, fixture["doc"], fixture["valid"], mode, mapping, epsilon, state, end, method)
        outputs.append(o)
    return torch.cat(outputs, dim=1), state


def objective(output, valid):
    B, T, M = output.shape
    mask = torch.tensor(valid, dtype=torch.bool)
    if not mask.any():
        raise ValueError("objective has no valid outputs")
    b = torch.arange(B, dtype=DTYPE)[:, None, None]
    t = torch.arange(T, dtype=DTYPE)[None, :, None]
    m = torch.arange(M, dtype=DTYPE)[None, None, :]
    target = (1 + b - 2 * t + m) / 10
    return .5 * ((output[mask] - target.expand(B, T, M)[mask]) ** 2).sum() / (int(mask.sum()) * M)


def numerator_gradients(q, k, v, upstream, doc, valid):
    """Algorithm 1 numerator only, q/k already feature-mapped."""
    B, T, C = q.shape
    M = v.shape[-1]
    dq, dk, dv = torch.zeros_like(q), torch.zeros_like(k), torch.zeros_like(v)
    for b in range(B):
        S, current = q.new_zeros(C, M), None
        for t in range(T):
            if not valid[b][t]:
                continue
            if doc[b][t] != current:
                S, current = torch.zeros_like(S), doc[b][t]
            S = S + torch.outer(k[b, t], v[b, t])
            dq[b, t] = S @ upstream[b, t]
        A, current = q.new_zeros(C, M), None
        for t in reversed(range(T)):
            if not valid[b][t]:
                continue
            if doc[b][t] != current:
                A, current = torch.zeros_like(A), doc[b][t]
            A = A + torch.outer(q[b, t], upstream[b, t])
            dk[b, t] = A @ v[b, t]
            dv[b, t] = A.T @ k[b, t]
    return {"q": dq, "k": dk, "v": dv}


def serialize(state):
    return {k: [t.detach().tolist() for t in value] if k in ("S", "z") else value
            for k, value in state.items()}


def metadata(fixture, cursor):
    current, seen, counts = [], [], []
    for docs, valid in zip(fixture["doc"], fixture["valid"]):
        c, s, n = None, [], 0
        for d, ok in zip(docs[:cursor], valid[:cursor]):
            if ok:
                if d != c:
                    c, n = d, 0
                    s.append(d)
                n += 1
        current.append(c)
        seen.append(s)
        counts.append(n)
    return {"current_doc": current, "seen_doc_ids": seen, "doc_valid_count": counts}


def checkpoint(state, mode, mapping="positive", epsilon=0.0):
    return {"schema": 1, "fixture_sha256": digest(HERE / "fixture.json"),
            "program_sha256": digest(__file__), "mode": mode, "mapping": mapping,
            "epsilon": epsilon, "dtype": "float64", "state": serialize(state)}


def load_checkpoint(payload, fixture, mode, mapping="positive", epsilon=0.0):
    expected = {"schema": 1, "fixture_sha256": digest(HERE / "fixture.json"),
                "program_sha256": digest(__file__), "mode": mode,
                "mapping": mapping, "epsilon": epsilon, "dtype": "float64"}
    if any(payload.get(k) != value for k, value in expected.items()):
        raise ValueError("checkpoint identity/config mismatch")
    # The caller fixture must be the same immutable bytes' parsed data.
    if fixture != read_fixture():
        raise ValueError("fixture content mismatch")
    raw = payload["state"]
    cursor = raw.get("cursor")
    B, T, C = len(fixture["Q"]), len(fixture["Q"][0]), len(fixture["Q"][0][0])
    M = len(fixture["V"][0][0])
    if type(cursor) is not int or not 0 <= cursor <= T:
        raise ValueError("bad checkpoint cursor")
    if any(raw.get(k) != value for k, value in metadata(fixture, cursor).items()):
        raise ValueError("checkpoint document metadata does not match its prefix")
    S = as_tensor(raw["S"])
    if S.shape != (B, C, M) or not torch.isfinite(S).all():
        raise ValueError("checkpoint state must be finite with correct shape")
    restored = dict(raw, S=list(S.unbind()))
    if mode == "linear":
        z = as_tensor(raw["z"])
        if z.shape != (B, C) or not torch.isfinite(z).all():
            raise ValueError("checkpoint z must be finite with correct shape")
        restored["z"] = list(z.unbind())
    elif "z" in raw:
        raise ValueError("KDA checkpoint must not carry a normalization state")
    return restored


def max_error(a, b):
    return float((a.detach() - b.detach()).abs().max())


def generate_report():
    import oracle
    fixture = read_fixture()
    report = {"schema": 1, "runtime": {"python": platform.python_version(), "torch": torch.__version__,
              "device": "cpu", "dtype": "float64", "threads": torch.get_num_threads()},
              "fixture_sha256": digest(HERE / "fixture.json"), "program_sha256": digest(__file__),
              "oracle_sha256": digest(HERE / "oracle.py"), "source_ids": fixture["sources"],
              "valid_count": sum(map(sum, fixture["valid"])), "objective_denominator": 30,
              "linear": {}, "kda": {}}
    for mapping in fixture["mappings"]:
        for eps in fixture["epsilons"]:
            x = inputs(fixture, mapping=mapping, gradients=True)
            exp, S, z = normalized_explicit(x, fixture["doc"], fixture["valid"], mapping, eps)
            out, state = chunked(x, fixture, mapping=mapping, epsilon=eps)
            direct, scalar_state = oracle.linear({k: v.detach().tolist() for k, v in x.items()}, fixture, mapping, eps)
            grads_e = torch.autograd.grad(objective(exp, fixture["valid"]), tuple(x.values()))
            grads_r = torch.autograd.grad(objective(out, fixture["valid"]), tuple(x.values()))
            name = f"{mapping}/eps={eps:g}"
            report["linear"][name] = {"output": out.detach().tolist(), "state": serialize(state),
                "loss_probe": float(objective(out.detach(), fixture["valid"])),
                "explicit_error": max_error(out, exp), "oracle_error": max_error(out, as_tensor(direct)),
                "final_S_error": max_error(torch.stack(state["S"]), S),
                "final_z_error": max_error(torch.stack(state["z"]), z),
                "oracle_state_error": max_error(torch.stack(state["S"]), as_tensor(scalar_state["S"])),
                "gradient_error": max(max_error(a, b) for a, b in zip(grads_e, grads_r)),
                "gradients": {k: g.tolist() for k, g in zip(x, grads_r)}}
    x = inputs(fixture, "kda", gradients=True)
    reference, reference_state = chunked(x, fixture, "kda")
    gref = torch.autograd.grad(objective(reference, fixture["valid"]), tuple(x.values()), retain_graph=True)
    direct, scalar_state = oracle.kda({k: v.detach().tolist() for k, v in x.items()}, fixture)
    report["kda"] = {"output": reference.detach().tolist(), "state": serialize(reference_state),
        "loss_probe": float(objective(reference.detach(), fixture["valid"])),
        "oracle_error": max_error(reference, as_tensor(direct)),
        "oracle_state_error": max_error(torch.stack(reference_state["S"]), as_tensor(scalar_state["S"])),
        "gradients": {k: g.tolist() for k, g in zip(x, gref)}, "methods": {}}
    for method in ["error", "transition", "ut"]:
        for plan in fixture["chunk_plans"]:
            output, state = chunked(x, fixture, "kda", method=method, chunks=plan)
            grads = torch.autograd.grad(objective(output, fixture["valid"]), tuple(x.values()))
            report["kda"]["methods"][f"{method}/{plan}"] = {"output_error": max_error(reference, output),
                "state_error": max_error(torch.stack(reference_state["S"]), torch.stack(state["S"])),
                "gradient_error": max(max_error(a, b) for a, b in zip(gref, grads))}
    report["state_bytes"] = {"one_head_linear_float64": 64, "batch2_linear_float64": 128,
                              "one_head_kda_float64": 48, "batch2_kda_float64": 96,
                              "excludes": "identity metadata, weights, output buffers, autograd graph, hybrid KV"}
    report["underflow"] = {"exp_minus1000": math.exp(-1000), "exp_minus1001": math.exp(-1001),
        "ratio": "undefined 0/0 (stdlib raises ZeroDivisionError; torch produces NaN)",
        "exp_difference": math.exp(-1)}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    if args.output_dir is not None and args.output_dir.exists():
        parser.error("output directory already exists; refusing to overwrite")
    report = generate_report()
    if args.output_dir is not None:
        args.output_dir.mkdir(parents=True, exist_ok=False)
        (args.output_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")
        fixture = read_fixture()
        (args.output_dir / "fixture.json").write_bytes((HERE / "fixture.json").read_bytes())
        for mode in ["linear", "kda"]:
            x = inputs(fixture, mode)
            _, state = stream(x, fixture["doc"], fixture["valid"], mode, stop=3)
            (args.output_dir / f"{mode}-checkpoint-3.json").write_text(
                json.dumps(checkpoint(state, mode), ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    print(json.dumps({"valid_count": report["valid_count"], "objective_denominator": 30,
                      "linear_conditions": len(report["linear"]), "kda_conditions": len(report["kda"]["methods"]),
                      "output_dir": str(args.output_dir) if args.output_dir else None}, ensure_ascii=False))


if __name__ == "__main__":
    main()
