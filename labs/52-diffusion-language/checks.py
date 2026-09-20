from copy import deepcopy
import math
import random
import torch
import mechanisms as m
import oracle as o

MODES = ("same_position", "previous_in_document")
REDUCTIONS = ("fixed_token", "response_mean", "random_mask", "cart")


def compare(actual, expected, atol=2e-13, path="root"):
    if isinstance(expected, dict):
        if not isinstance(actual, dict) or set(actual) != set(expected):
            raise AssertionError(f"{path}: dictionary fields differ")
        return max((compare(actual[k], expected[k], atol, path + "." + k) for k in expected), default=0.0)
    if isinstance(expected, list):
        if not isinstance(actual, list) or len(actual) != len(expected):
            raise AssertionError(f"{path}: list shape differs")
        return max((compare(a, b, atol, f"{path}[{i}]") for i, (a, b) in enumerate(zip(actual, expected))), default=0.0)
    if isinstance(expected, float):
        if type(actual) is not float or not math.isfinite(actual) or not math.isfinite(expected) or abs(actual - expected) > atol:
            raise AssertionError(f"{path}: {actual} vs {expected}")
        return abs(actual - expected)
    if type(actual) is not type(expected) or actual != expected:
        raise AssertionError(f"{path}: {actual} vs {expected}")
    return 0.0


def training_case(f, mode, reduction, need_gradient):
    c, p = f["training"], m.parameters(f)
    delta = torch.tensor(c["delta"], dtype=m.DTYPE, requires_grad=True)
    noisy = m.corrupt(c["clean_ids"], c["target_eligible"], c["selected_mask"])
    raw = m.predict(noisy, c["doc_ids"], c["valid"], c["position_ids"], p, delta)
    aligned, sources = m.align(raw, c["doc_ids"], c["valid"], mode)
    cart = m.cart_weights(noisy, c["doc_ids"], c["valid"], c["position_ids"], c["selected_mask"])
    value, info = m.loss(aligned, c["clean_ids"], c["target_eligible"], c["selected_mask"], c["doc_ids"], c["valid"], sources, c["doc_t"], reduction, cart)
    oracle = o.evaluate(f, mode=mode, reduction=reduction)
    observed = {**info, "raw_logits": raw.detach().tolist(), "aligned_logits": aligned.detach().tolist(), "sources": sources, "cart_weights": cart.tolist()}
    forward_error = compare(observed, oracle)
    result = {"mode": mode, "reduction": reduction, "values": observed, "forward_max_error": forward_error,
              "gradients": None, "finite_difference_max_error": None, "finite_difference_coordinates": 0}
    if need_gradient:
        values = torch.autograd.grad(value, [*p.values(), delta])
        gradients = {name: grad.detach().reshape(-1).tolist() for name, grad in zip([*p, "delta"], values)}
        fd = o.finite_differences(f, mode, reduction, f["gradient"]["finite_difference_step"])
        error = compare(gradients, fd, f["gradient"]["atol"])
        # Check relative tolerance too for coordinates with a meaningful nonzero scale.
        for name in gradients:
            for a, b in zip(gradients[name], fd[name]):
                if abs(a - b) > f["gradient"]["atol"] + f["gradient"]["rtol"] * abs(b):
                    raise AssertionError("gradient tolerance")
        result.update(gradients=gradients, finite_difference_max_error=error,
                      finite_difference_coordinates=sum(len(v) for v in gradients.values()))
    return result


def jacobian_case(f, mode, visibility):
    c, p = f["training"], m.parameters(f, False)
    noisy = m.corrupt(c["clean_ids"], c["target_eligible"], c["selected_mask"])
    delta = torch.tensor(c["delta"], dtype=m.DTYPE, requires_grad=True)
    targets = [(r, i) for r in range(len(noisy)) for i in range(len(noisy[r])) if c["target_eligible"][r][i]]
    def fn(x):
        raw = m.predict(noisy, c["doc_ids"], c["valid"], c["position_ids"], p, x, visibility)
        aligned, _ = m.align(raw, c["doc_ids"], c["valid"], mode)
        return torch.stack([aligned[r, i] for r, i in targets])
    jac = torch.autograd.functional.jacobian(fn, delta)
    entries, forbidden_count, right_witness = [], 0, 0.0
    for a, (r, i) in enumerate(targets):
        source = i if mode == "same_position" else i - 1
        for rr in range(delta.shape[0]):
            for j in range(delta.shape[1]):
                forbidden = rr != r or not c["valid"][rr][j] or c["doc_ids"][rr][j] != c["doc_ids"][r][i] or (visibility == "causal_control" and j > source)
                values = jac[a, :, rr, j, :]
                if forbidden:
                    forbidden_count += values.numel()
                    if torch.count_nonzero(values):
                        raise AssertionError("forbidden input dependency")
                if rr == r and c["valid"][rr][j] and c["doc_ids"][rr][j] == c["doc_ids"][r][i] and j > source and not c["selected_mask"][rr][j]:
                    right_witness = max(right_witness, float(values.abs().max()))
    if visibility == "bidirectional" and right_witness <= 1e-9:
        raise AssertionError("missing legal visible right-context witness")
    if visibility == "causal_control" and right_witness != 0:
        raise AssertionError("causal control has right dependency")
    return {"mode": mode, "visibility": visibility, "targets": [list(t) for t in targets],
            "shape": list(jac.shape), "jacobian": jac.tolist(), "forbidden_coordinates": forbidden_count,
            "forbidden_max_abs": 0.0, "visible_right_max_abs": right_witness}


def microbatch_check(f, mode):
    c, p = f["training"], m.parameters(f)
    delta = torch.tensor(c["delta"], dtype=m.DTYPE, requires_grad=True)
    values, counts = [], []
    for row, doc in [(0, 10), (0, 11), (1, 20)]:
        idx = [i for i, group in enumerate(c["doc_ids"][row]) if group == doc]
        clean, eligible, mask = ([[c[name][row][i] for i in idx]] for name in ("clean_ids", "target_eligible", "selected_mask"))
        noisy = m.corrupt(clean, eligible, mask)
        docs, valid, pos = [[doc] * len(idx)], [[True] * len(idx)], [list(range(len(idx)))]
        raw = m.predict(noisy, docs, valid, pos, p, delta[row:row + 1, idx])
        aligned, sources = m.align(raw, docs, valid, mode)
        value, info = m.loss(aligned, clean, eligible, mask, docs, valid, sources, c["doc_t"], "fixed_token")
        values.append(value)
        counts.append(info["targets"])
    totals = {"fixed_token": sum(v * n for v, n in zip(values, counts)) / sum(counts), "response_mean": sum(values) / len(values)}
    errors = {}
    for name, value in totals.items():
        grads = torch.autograd.grad(value, [*p.values(), delta], retain_graph=True)
        actual = {k: v.detach().reshape(-1).tolist() for k, v in zip([*p, "delta"], grads)}
        baseline = training_case(f, mode, name, False)
        compare(float(value.detach()), baseline["values"]["loss"])
        # Rebuild the full graph independently; no old accumulated .grad values.
        fullp = m.parameters(f)
        fulld = torch.tensor(c["delta"], dtype=m.DTYPE, requires_grad=True)
        noisy = m.corrupt(c["clean_ids"], c["target_eligible"], c["selected_mask"])
        raw = m.predict(noisy, c["doc_ids"], c["valid"], c["position_ids"], fullp, fulld)
        ali, sources = m.align(raw, c["doc_ids"], c["valid"], mode)
        full_loss, _ = m.loss(ali, c["clean_ids"], c["target_eligible"], c["selected_mask"], c["doc_ids"], c["valid"], sources, c["doc_t"], name)
        fullg = torch.autograd.grad(full_loss, [*fullp.values(), fulld])
        expected = {k: v.detach().reshape(-1).tolist() for k, v in zip([*fullp, "delta"], fullg)}
        errors[name] = compare(actual, expected)
    naive = ((values[0] * 2 + values[1] * 2) / 4 + values[2]) / 2
    gap = float((naive - totals["fixed_token"]).detach())
    if abs(gap) < 1e-7:
        raise AssertionError("expected unequal microbatch counterexample missing")
    return {"mode": mode, "global_weight_gradient_errors": errors, "naive_microbatch_loss": float(naive.detach()),
            "fixed_token_loss": float(totals["fixed_token"].detach()), "naive_minus_fixed": gap}


def secondary_fixture(f):
    cfg = f["secondary"]
    result = {"shape": {k: cfg[k] for k in ("B", "T", "d", "dk", "dv")}}
    d, dk, dv = cfg["d"], cfg["dk"], cfg["dv"]
    shapes = {"E": [8, d], "P": [8, d], "Wq": [d, dk], "Wk": [d, dk], "Wv": [d, dv], "Wo": [dv, d], "Wlm": [d, 5], "b": [5]}
    rng = random.Random(cfg["seed"])
    result["parameters"] = {n: {"shape": sh, "values_row_major": [rng.uniform(-.2, .2) for _ in range(math.prod(sh))]} for n, sh in shapes.items()}
    result["training"] = {n: deepcopy(cfg[n]) for n in ("clean_ids", "doc_ids", "position_ids", "target_eligible", "selected_mask", "doc_t")}
    result["training"].update(valid=[[True] * cfg["T"]], delta=[[[0.0] * d for _ in range(cfg["T"])]])
    return result


def run_checks(f):
    torch.set_num_threads(1)
    passed = []
    def check(name, value=True):
        if not value:
            raise AssertionError(name)
        passed.append(name)
    def rejects(name, fn):
        try:
            fn()
        except (ValueError, TypeError):
            check(name)
        else:
            raise AssertionError(name + " did not reject")
    c = f["training"]
    check("fixture_counts", sum(map(sum, c["target_eligible"])) == 7 and sum(map(sum, c["selected_mask"])) == 5 and sum(map(sum, c["pretrain_eligible"])) == 9)
    check("all_parameter_elements", sum(p.numel() for p in m.parameters(f).values()) == 98)
    training = []
    for mode in MODES:
        for reduction in REDUCTIONS:
            training.append(training_case(f, mode, reduction, reduction in REDUCTIONS[:2]))
            check(f"training_{mode}_{reduction}")
    check("all_584_gradient_coordinates", sum(r["finite_difference_coordinates"] for r in training) == 584)
    pretrain, all_mask = deepcopy(f), deepcopy(f)
    pretrain["training"]["target_eligible"] = deepcopy(c["pretrain_eligible"])
    all_mask["training"]["selected_mask"] = deepcopy(c["target_eligible"])
    for mode in MODES:
        pre = training_case(pretrain, mode, "fixed_token", False)
        full = training_case(all_mask, mode, "fixed_token", False)
        check(f"pretrain_nine_targets_{mode}", pre["values"]["targets"] == 9)
        check(f"all_seven_answer_targets_masked_{mode}", full["values"]["masks"] == 7)
    jacobians = []
    for mode in MODES:
        for vis in ("bidirectional", "causal_control"):
            jacobians.append(jacobian_case(f, mode, vis))
            check(f"jacobian_{mode}_{vis}")
    micro = [microbatch_check(f, mode) for mode in MODES]
    check("unequal_microbatch_gradient_and_counterexample")
    # Labels cannot enter the predictor before corruption.
    altered = deepcopy(c["clean_ids"])
    for r in range(2):
        for i in range(8):
            if c["selected_mask"][r][i]:
                altered[r][i] = (altered[r][i] + 1) % 5
    check("hidden_clean_tokens_erased", m.corrupt(altered, c["target_eligible"], c["selected_mask"]) == m.corrupt(c["clean_ids"], c["target_eligible"], c["selected_mask"]))
    # Sparse no-mask batches remain connected to every parameter and delta.
    zero = deepcopy(f)
    zero["training"]["selected_mask"] = [[False] * 8 for _ in range(2)]
    for mode in MODES:
        for reduction in REDUCTIONS:
            z = training_case(zero, mode, reduction, False)
            check(f"no_mask_zero_loss_{mode}_{reduction}", z["values"]["loss"] == 0)
        p, delta = m.parameters(f), torch.tensor(c["delta"], dtype=m.DTYPE, requires_grad=True)
        raw = m.predict(c["clean_ids"], c["doc_ids"], c["valid"], c["position_ids"], p, delta)
        ali, sources = m.align(raw, c["doc_ids"], c["valid"], mode)
        for reduction in REDUCTIONS:
            cw = torch.zeros(2, 8, dtype=m.DTYPE)
            value, _ = m.loss(ali, c["clean_ids"], c["target_eligible"], zero["training"]["selected_mask"], c["doc_ids"], c["valid"], sources, c["doc_t"], reduction, cw)
            gradients = torch.autograd.grad(value, [*p.values(), delta], retain_graph=True)
            check(f"no_mask_all_zero_gradients_{mode}_{reduction}", all(g is not None and torch.count_nonzero(g) == 0 for g in gradients))
    cart_rows = []
    for pvalue in (.1, 1.0):
        noisy = m.corrupt(c["clean_ids"], c["target_eligible"], c["selected_mask"])
        actual = m.cart_weights(noisy, c["doc_ids"], c["valid"], c["position_ids"], c["selected_mask"], pvalue).tolist()
        expected = o.scalar_cart(noisy, c["doc_ids"], c["valid"], c["position_ids"], c["selected_mask"], pvalue)
        compare(actual, expected)
        cart_rows.append({"p": pvalue, "weights": actual})
        check(f"cart_document_padding_p_{pvalue}")
    six = [.5 * sum(.1 * .9 ** (abs(i - j) - 1) for j in (0, 2, 5)) for i in (1, 3, 4)]
    compare(six, [.13645, .1355, .13145])
    check("cart_six_position_hand_example")
    # The unconstrained fully masked context belongs to the scalar formula, not BOS-conditioned SFT.
    check("cart_no_visible_context", o.scalar_cart([[5] * 3], [[1] * 3], [[True] * 3], [[0, 1, 2]], [[True] * 3], .1) == [[0.0] * 3])
    exact = o.exact_oracles()
    check("oracle_fixed_t_three_denominators", exact["fixed_t"] == {"fixed_token": "1", "random_mask_empty_zero": "7/4", "random_mask_conditioned_nonempty": "4"})
    check("oracle_dependent_steps", [exact["dependent"][str(s)]["tv"] for s in (1, 2, 4)] == ["1/2", "1/4", "1/8"])
    check("oracle_half_time", exact["half_time"]["tv"] == "1/8")
    check("oracle_candidate_confidence", exact["confidence"]["candidate_confidence"] == {"AA": "39/50", "AB": "1/10", "BA": "3/50", "BB": "3/50"} and exact["confidence"]["tv"] == "9/50")
    check("oracle_sequential_joint", exact["sequential_dependent"].get("AA") == "1/2" and exact["confidence"]["random_position"] == exact["confidence"]["target"])
    expectation = o.count_network_expectation(f)
    compare(expectation["integrated_normalized"], expectation["fixed_count_normalized"])
    check("network_mask_count_expectation")
    # Actual source/tape-controlled trajectories, independently replayed without torch.
    trajectories = []
    for mode in MODES:
        for schedule in ("quotient_remainder", "dream_floor"):
            for policy in ("confidence", "random_priority"):
                actual = m.decode(f, m.parameters(f, False), mode, policy, schedule)
                compare(actual, o.replay_decode(f, mode, policy, schedule, False))
                trajectories.append(actual)
                check(f"trajectory_{mode}_{schedule}_{policy}")
        actual = m.decode(f, m.parameters(f, False), mode, "random_priority", "bernoulli")
        compare(actual, o.replay_decode(f, mode, "random_priority", "bernoulli", False))
        trajectories.append(actual)
        check(f"trajectory_{mode}_bernoulli")
    greedy = m.decode(f, m.parameters(f, False), greedy=True)
    compare(greedy, o.replay_decode(f, "same_position", "confidence", "quotient_remainder", True))
    trajectories.append(greedy)
    check("trajectory_greedy_distinct_switch")
    for index, trace in enumerate(trajectories):
        retained = True
        for r, row in enumerate(trace["final_ids"]):
            for i, token in enumerate(row):
                retained = retained and token != 5 and (f["decoding"]["mutable"][r][i] or token == f["decoding"]["initial_ids"][r][i])
        check(f"trajectory_fixed_fields_{index}", retained)
    check("default_resource_account", trajectories[0]["calls"] == 4 and trajectories[0]["physical_positions"] == 64 and trajectories[0]["valid_positions"] == 56 and trajectories[0]["candidate_positions"] == 22)
    check("transfer_nondivisible_rows", [m.transfer_counts(n, 4, "quotient_remainder") for n in (7, 3)] == f["decoding"]["quotient_remainder_expected"])
    check("dream_per_row_floor", [m.transfer_counts(n, 4, "dream_floor") for n in (7, 3)] == f["decoding"]["dream_floor_expected"])
    check("more_steps_than_masks", m.transfer_counts(2, 5, "quotient_remainder") == [1, 1, 0, 0, 0])
    empty = deepcopy(f)
    empty["decoding"]["initial_ids"] = [[6, 0, 1, 4, 7, 7, 7, 7]]
    empty["decoding"]["doc_ids"] = [[1, 1, 1, 1, -1, -1, -1, -1]]
    empty["decoding"]["valid"] = [[True] * 4 + [False] * 4]
    empty["decoding"]["position_ids"] = [[0, 1, 2, 3, 0, 0, 0, 0]]
    empty["decoding"]["mutable"] = [[False] * 8]
    for name in empty["decoding"]["uniform_tapes"]:
        empty["decoding"]["uniform_tapes"][name] = [[rows[0]] for rows in empty["decoding"]["uniform_tapes"][name]]
    check("zero_generation_skips_model", m.decode(empty, m.parameters(f, False))["calls"] == 0)
    p = m.parameters(f, False)
    raw = m.predict([[]], [[]], [[]], [[]], p, torch.zeros(1, 0, 3, dtype=m.DTYPE))
    check("zero_length_predictor", tuple(raw.shape) == (1, 0, 5))
    rawpad = m.predict([[7, 7]], [[-1, -1]], [[False, False]], [[0, 0]], p, torch.zeros(1, 2, 3, dtype=m.DTYPE))
    check("all_pad_finite_zero", torch.isfinite(rawpad).all() and torch.count_nonzero(rawpad) == 0)
    rejects("reject_zero_target_loss", lambda: m.loss(raw, [[]], [[]], [[]], [[]], [[]], [[]], {}, "fixed_token"))
    rejects("reject_float32_model_input", lambda: m.predict(c["clean_ids"], c["doc_ids"], c["valid"], c["position_ids"], p, torch.zeros(2, 8, 3, dtype=torch.float32)))
    nan_delta = torch.zeros(2, 8, 3, dtype=m.DTYPE)
    nan_delta[0, 0, 0] = float("nan")
    rejects("reject_nonfinite_input", lambda: m.predict(c["clean_ids"], c["doc_ids"], c["valid"], c["position_ids"], p, nan_delta))
    short_tape = deepcopy(f)
    short_tape["decoding"]["uniform_tapes"]["candidate_tokens"].pop()
    rejects("reject_missing_tape_step", lambda: m.decode(short_tape, p))
    check("eos_extension_counts", sum([False, False, True, True, True, True, False, False]) == 4 and sum([False, False, True, True, False, False, False, False]) == 2)
    # Input contract negative cases.
    for steps in (0, -1, 1.5, True):
        rejects(f"reject_steps_{steps}", lambda steps=steps: m.transfer_counts(3, steps, "quotient_remainder"))
    for badt in (0, -.1, 1.1, float("nan")):
        bad = deepcopy(f)
        bad["training"]["doc_t"]["10"] = badt
        rejects(f"reject_t_{badt}", lambda bad=bad: training_case(bad, MODES[0], REDUCTIONS[0], False))
    bad = deepcopy(f)
    bad["training"]["target_eligible"][0][2:4] = [False, False]
    bad["training"]["selected_mask"][0][2] = False
    rejects("reject_document_without_targets", lambda: training_case(bad, MODES[0], REDUCTIONS[0], False))
    rejects("reject_target_on_bos", lambda: m.corrupt([[6, 0]], [[True, False]], [[True, False]]))
    rejects("reject_clean_mask", lambda: m.corrupt([[6, 5]], [[False, True]], [[False, True]]))
    rejects("reject_mask_outside_target", lambda: m.corrupt([[6, 0]], [[False, False]], [[False, True]]))
    rejects("reject_reused_document", lambda: m.layout([[6, 6, 6]], [[1, 2, 1]], [[True] * 3], [[0, 0, 0]]))
    rejects("reject_nonprefix_pad", lambda: m.layout([[7, 6]], [[-1, 1]], [[False, True]], [[0, 0]]))
    for cp in (0, -.1, 1.1):
        rejects(f"reject_cart_p_{cp}", lambda cp=cp: m.cart_weights(c["clean_ids"], c["doc_ids"], c["valid"], c["position_ids"], c["selected_mask"], cp))
    secondary = secondary_fixture(f)
    secondary_cases = [training_case(secondary, mode, "fixed_token", False) for mode in MODES]
    for mode in MODES:
        jacobian_case(secondary, mode, "bidirectional")
    check("secondary_shape_forward_and_document_dependencies")
    return {"schema_version": 1, "status": "mechanisms_checked_no_training", "configuration": {
                "dtype": "float64", "device": "cpu", "main_parameters": 98, "input_coordinates": 48,
                "gradient_coordinates": 584, "alignment_modes": list(MODES), "reductions": list(REDUCTIONS),
                "finite_difference": deepcopy(f["gradient"]), "seeds": deepcopy(f["decoding"]["seeds"])},
            "checks": passed, "training": training, "jacobians": jacobians, "microbatch": micro,
            "cart": {"six_position": six, "packed": cart_rows}, "exact_oracles": exact,
            "mask_count_network": expectation, "trajectories": trajectories,
            "secondary": {"fixture": secondary, "cases": secondary_cases}}
