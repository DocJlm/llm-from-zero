"""Independent review cases for frozen Lab50; no edits to the frozen package.

Predeclared design: seed 50917; B=3,T=7,C=3,M=2; leading/internal/trailing
padding, one wholly padded batch, two document layouts, nonzero initial state.
Use a new linear functional rather than the author's loss; normalized analytic
Jacobians include the denominator, and KDA is expanded into time-ordered products.
The saved verifier probe deliberately changes only checkpoint epsilon metadata.
"""
import copy
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/50-linear-state"
sys.path.insert(0, str(LAB))
import torch
import linear_state as impl
import verify_saved

torch.set_num_threads(1)
torch.manual_seed(50917)
DT = torch.float64


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def identities():
    freeze = json.loads((ROOT / "research/reading/linear-state-lab-freeze.json").read_text(encoding="utf-8"))
    result = {}
    for group in ("files", "read_only_source_identities"):
        for entry in freeze[group]:
            p = ROOT / entry["path"]
            assert sha(p) == entry["sha256"], entry["path"]
            assert p.stat().st_size == entry["bytes"], entry["path"]
        result[group] = len(freeze[group])
    return result


def maxerr(a, b):
    return float((a.detach() - b.detach()).abs().max())


def leaves(x):
    return {k: v.detach().clone().requires_grad_() for k, v in x.items()}


def phi(x, mapping):
    if mapping == "positive":
        return x, torch.ones_like(x)
    return torch.where(x < 0, x.exp(), x + 1), torch.where(x < 0, x.exp(), torch.ones_like(x))


def normalized_manual(x, fixture, upstream, mapping, epsilon):
    """Prefix pair sums and their full quotient-rule Jacobian, no autograd."""
    q, dqmap = phi(x["q"].detach(), mapping)
    k, dkmap = phi(x["k"].detach(), mapping)
    v = x["v"].detach()
    B, T, C = q.shape
    out = torch.zeros(B, T, v.shape[-1], dtype=DT)
    grad = {name: torch.zeros_like(value) for name, value in x.items()}
    numerator_only = torch.zeros_like(q)
    for b in range(B):
        for r in range(T):
            if not fixture["valid"][b][r]:
                continue
            ix = [i for i in range(r + 1) if fixture["valid"][b][i] and fixture["doc"][b][i] == fixture["doc"][b][r]]
            z = k[b, ix].sum(0)
            S = sum((torch.outer(k[b, i], v[b, i]) for i in ix), torch.zeros(C, v.shape[-1], dtype=DT))
            d = q[b, r] @ z + epsilon
            n = q[b, r] @ S
            g = upstream[b, r]
            out[b, r] = n / d
            grad["q"][b, r] = S @ g / d - z * (n @ g) / d.square()
            numerator_only[b, r] = S @ g / d
            for i in ix:
                grad["k"][b, i] += q[b, r] * ((v[b, i] @ g) / d - (n @ g) / d.square())
                grad["v"][b, i] += (q[b, r] @ k[b, i]) * g / d
    grad["q"] *= dqmap
    grad["k"] *= dkmap
    numerator_only *= dqmap
    return out, grad, numerator_only


def kda_expansion(x, fixture):
    """Every prefix is a fresh sum of ordered transition products (not a scan)."""
    B, T, C = x["q"].shape
    M = x["v"].shape[-1]
    out_batches, final = [], []
    for b in range(B):
        rows = []
        first_doc = next((fixture["doc"][b][i] for i in range(T) if fixture["valid"][b][i]), None)
        last_S = x["initial"][b]
        for r in range(T):
            if not fixture["valid"][b][r]:
                rows.append(x["v"][b, r] * 0)
                continue
            doc = fixture["doc"][b][r]
            ix = [i for i in range(r + 1) if fixture["valid"][b][i] and fixture["doc"][b][i] == doc]
            initial = x["initial"][b] if doc == first_doc else torch.zeros(C, M, dtype=DT)
            transitions, writes = [], []
            for i in ix:
                key = x["k"][b, i] / x["k"][b, i].norm()
                transitions.append((torch.eye(C, dtype=DT) - x["beta"][b, i] * torch.outer(key, key)) @ torch.diag(x["logalpha"][b, i].exp()))
                writes.append(x["beta"][b, i] * torch.outer(key, x["v"][b, i]))
            total = torch.eye(C, dtype=DT)
            for A in transitions:
                total = A @ total
            last_S = total @ initial
            for j, write in enumerate(writes):
                tail = torch.eye(C, dtype=DT)
                for A in transitions[j + 1:]:
                    tail = A @ tail
                last_S = last_S + tail @ write
            query = x["q"][b, r] / x["q"][b, r].norm() / math.sqrt(C)
            rows.append(query @ last_S)
        out_batches.append(torch.stack(rows))
        final.append(last_S)
    return torch.stack(out_batches), torch.stack(final)


def directional(x, objective, gradients):
    directions = {name: torch.randn_like(value) for name, value in x.items()}
    norm = sum((v.square().sum() for v in directions.values())).sqrt()
    directions = {name: value / norm for name, value in directions.items()}
    analytic = float(sum((gradients[name] * directions[name]).sum() for name in x))
    h = 1e-6
    plus = {name: value.detach() + h * directions[name] for name, value in x.items()}
    minus = {name: value.detach() - h * directions[name] for name, value in x.items()}
    finite = float((objective(plus) - objective(minus)) / (2 * h))
    assert abs(analytic - finite) < 2e-8, (analytic, finite)
    return {"analytic": analytic, "centered_fd": finite, "absolute_error": abs(analytic - finite), "h": h}


def main():
    before = identities()
    B, T, C, M = 3, 7, 3, 2
    fixture = {
        "doc": [[-1, 7, -1, 7, 9, -1, 9], [7, -1, 7, 8, 8, 8, -1], [-1] * T],
        "valid": [[False, True, False, True, True, False, True], [True, False, True, True, True, True, False], [False] * T],
    }
    base = {"q": .4 + torch.rand(B, T, C, dtype=DT), "k": .4 + torch.rand(B, T, C, dtype=DT), "v": torch.randn(B, T, M, dtype=DT)}
    upstream = torch.randn(B, T, M, dtype=DT)
    linear_results = {}
    for mapping in ("positive", "elu_plus_one"):
        x = leaves(base)
        if mapping != "positive":
            # Both signs, away from the ELU join at zero.
            for name in ("q", "k"):
                signs = torch.where(torch.rand(B, T, C) < .5, -1., 1.).to(DT)
                x[name] = (signs * (x[name].detach() + .1)).requires_grad_()
        eps = .2
        out, state = impl.stream(x, fixture["doc"], fixture["valid"], mapping=mapping, epsilon=eps)
        auto = dict(zip(x, torch.autograd.grad((out * upstream).sum(), tuple(x.values()))))
        expected, analytic, wrong = normalized_manual(x, fixture, upstream, mapping, eps)
        e = max(maxerr(out, expected), *(maxerr(auto[n], analytic[n]) for n in x))
        assert e < 3e-12
        wrong_error = maxerr(wrong, auto["q"])
        assert wrong_error > .01
        fd = directional(x, lambda xx: (normalized_manual(xx, fixture, upstream, mapping, eps)[0] * upstream).sum(), auto)
        chunk_errors = {}
        for chunks in ([2, 1, 4], [1, 3, 2, 1]):
            other, st = impl.chunked(x, fixture, mapping=mapping, epsilon=eps, chunks=chunks)
            ce = max(maxerr(out, other), maxerr(torch.stack(state["S"]), torch.stack(st["S"])), maxerr(torch.stack(state["z"]), torch.stack(st["z"])))
            assert ce < 3e-12
            chunk_errors[str(chunks)] = ce
        assert out[2].count_nonzero() == 0
        assert state["S"][2].count_nonzero() == 0 and state["z"][2].count_nonzero() == 0
        linear_results[mapping] = {"output_and_full_chain_rule_max_error": e, "omit_denominator_derivative_q_error": wrong_error, "directional": fd, "chunks": chunk_errors}

    x = leaves({"q": torch.randn(B, T, C, dtype=DT), "k": torch.randn(B, T, C, dtype=DT), "v": torch.randn(B, T, M, dtype=DT), "beta": .2 + .6 * torch.rand(B, T, dtype=DT), "logalpha": -.05 - .45 * torch.rand(B, T, C, dtype=DT), "initial": torch.randn(B, C, M, dtype=DT)})
    ref_out, ref_S = kda_expansion(x, fixture)
    ref_grads = dict(zip(x, torch.autograd.grad((ref_out * upstream).sum(), tuple(x.values()))))
    kda_results = {}
    for method in ("error", "transition", "ut"):
        for plan in ([7], [2, 1, 4], [1, 3, 2, 1]):
            out, state = impl.chunked(x, fixture, mode="kda", method=method, chunks=plan)
            grads = dict(zip(x, torch.autograd.grad((out * upstream).sum(), tuple(x.values()))))
            e = max(maxerr(ref_out, out), maxerr(ref_S, torch.stack(state["S"])), *(maxerr(ref_grads[n], grads[n]) for n in x))
            assert e < 5e-12
            assert "z" not in state
            assert sum(v.numel() for v in state["S"]) == B * C * M == 18
            assert maxerr(state["S"][2], x["initial"][2]) == 0
            kda_results[f"{method}/{plan}"] = e
    fd = directional(x, lambda xx: (kda_expansion(xx, fixture)[0] * upstream).sum(), ref_grads)
    reset_x = {n: v.detach().clone() for n, v in x.items()}
    reset_x["initial"] += 10
    changed, _ = kda_expansion(reset_x, fixture)
    doc_reset_error = max(maxerr(ref_out[0, [4, 6]], changed[0, [4, 6]]), maxerr(ref_out[1, [3, 4, 5]], changed[1, [3, 4, 5]]))
    assert doc_reset_error == 0 and maxerr(ref_out[0, 1], changed[0, 1]) > .01

    # First-token write has no own alpha attenuation; its previous state does.
    q = torch.tensor([[.3, -.6, .7]], dtype=DT)
    k = torch.tensor([[.5, .2, -.4]], dtype=DT)
    v = torch.tensor([[1.2, -.8]], dtype=DT)
    beta = torch.tensor([.4], dtype=DT)
    logalpha = torch.tensor([[-.1, -.7, -1.1]], dtype=DT)
    zero = torch.zeros(C, M, dtype=DT)
    got, _ = impl.kda_ut(q, k, v, beta, logalpha, zero)
    expected = beta[0] * (q[0] @ k[0]) * v
    diagonal_error = maxerr(got, expected)
    wrong_diagonal_error = maxerr(got, beta[0] * ((q[0] * logalpha[0].exp()) @ k[0]) * v)
    assert diagonal_error < 1e-15 and wrong_diagonal_error > .01

    # Narrow the actual checkpoint guarantee using the shipped, unchanged fixture.
    fixed = impl.read_fixture()
    fx = impl.inputs(fixed)
    changed_x = {n: value.clone() for n, value in fx.items()}
    changed_x["v"][0, 0, 0] += 10
    _, foreign_state = impl.stream(changed_x, fixed["doc"], fixed["valid"], stop=3)
    payload = impl.checkpoint(foreign_state, "linear")
    loaded = impl.load_checkpoint(payload, fixed, "linear")
    tail, _ = impl.stream(fx, fixed["doc"], fixed["valid"], state=loaded)
    full, _ = impl.stream(fx, fixed["doc"], fixed["valid"])
    prefix_binding_error = maxerr(tail, full[:, 3:])
    assert prefix_binding_error > 1
    assert maxerr(tail[0, 1:], full[0, 4:]) == 0

    # One focused complete saved-verifier invocation is needed to expose its
    # metadata scope; this is not a rerun of the author's 19 behavior groups.
    probe = ROOT / "research/linear-state-independent-checkpoint-probe"
    probe.mkdir(exist_ok=False)
    for name in ("report.json", "fixture.json", "linear-checkpoint-3.json", "kda-checkpoint-3.json"):
        (probe / name).write_bytes((LAB / "runs/cpu-fixed-v2" / name).read_bytes())
    altered = json.loads((probe / "linear-checkpoint-3.json").read_text(encoding="utf-8"))
    altered["epsilon"] = .25
    (probe / "linear-checkpoint-3.json").write_text(json.dumps(altered, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    verifier = verify_saved.verify(probe)
    loader_rejected = False
    try:
        impl.load_checkpoint(altered, fixed, "linear")
    except ValueError as exc:
        loader_rejected = "identity/config" in str(exc)
    assert verifier["verified"] is True and loader_rejected

    after = identities()
    assert before == after
    result = {"seed": 50917, "shape": [B, T, C, M], "new_fixture": fixture, "linear": linear_results, "kda_time_ordered_expansion_errors": kda_results, "kda_directional": fd, "new_document_initial_gradient_independence": doc_reset_error, "kda_numeric_state_float64_values": 18, "ut_diagonal_error": diagonal_error, "wrong_inclusive_own_decay_error": wrong_diagonal_error, "checkpoint_scope": {"changed_runtime_prefix_accepted": True, "same_document_tail_error": prefix_binding_error, "after_document_reset_error": 0, "altered_epsilon_saved_verifier_accepted": verifier["verified"], "altered_epsilon_loader_rejected": loader_rejected, "saved_verifier_call_purpose": "One metadata mutation; verifier also reexecuted its existing 468 scalar finite differences. These are not counted as new independent derivative cases."}, "frozen_identities_before_and_after": before, "source_sha256": sha(Path(__file__)), "scope": "CPU float64 mechanism checks only; no model inference, training quality, timing, throughput or GPU memory measurement."}
    target = ROOT / "research/reading/linear-state-independent-results.json"
    with target.open("x", encoding="utf-8") as fp:
        json.dump(result, fp, ensure_ascii=False, indent=2)
        fp.write("\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
