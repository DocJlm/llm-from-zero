"""The fixed Lab57 validation choice and deferred holdout protocol."""
from __future__ import annotations
from fractions import Fraction
import math

from mechanisms import (
    LAB, FIXTURE_SHA, add_delta, canonical, dare, digest, disjoint_mean,
    evaluate, file_sha, load_fixture, mask_for, mean, q, serial, subtract,
    task_arithmetic, ties, vector,
)

SEMANTIC_SOURCES = ("mechanisms.py", "protocol.py", "run_lab.py", "fixture.json")


def source_identities():
    return [{"name": name, "sha256": file_sha(LAB/name)} for name in SEMANTIC_SOURCES]


def compare(expected, actual, path="report"):
    """Exact structure/rationals, finite and tightly tolerant transcendental floats."""
    if type(expected) is not type(actual):
        raise ValueError(f"Type mismatch at {path}")
    if isinstance(expected, dict):
        if expected.keys() != actual.keys():
            raise ValueError(f"Keys mismatch at {path}")
        for key in expected:
            compare(expected[key], actual[key], f"{path}.{key}")
    elif isinstance(expected, list):
        if len(expected) != len(actual):
            raise ValueError(f"Length mismatch at {path}")
        for i, (a, b) in enumerate(zip(expected, actual)):
            compare(a, b, f"{path}[{i}]")
    elif isinstance(expected, float):
        if not math.isfinite(actual) or not math.isclose(expected, actual, rel_tol=1e-12, abs_tol=1e-12):
            raise ValueError(f"Float mismatch at {path}")
    elif expected != actual:
        raise ValueError(f"Value mismatch at {path}")


def make_candidate(fixture, name, values=None, *, members, recipe, ensemble=None):
    state = {"kind": "ensemble" if ensemble is not None else "single", "parameters": serial(values) if values is not None else None, "ensemble_parameters": [serial(p) for p in ensemble] if ensemble is not None else None}
    return {"id": name, "base_identity_sha256": fixture["base_identity_sha256"], "model_definition_sha256": digest(fixture["model_definition"]), **state, "state_sha256": digest(state), "members": list(members), "recipe": recipe}


def score(candidate, fixture, phase):
    if phase not in ("validation", "holdout"):
        raise ValueError("Unknown scoring phase")
    scores = {}
    for task in ("target", "retention"):
        name = f"{task}_{phase}"
        scores[task] = evaluate(candidate["parameters"], fixture["datasets"][name]["rows"], ensemble=candidate["ensemble_parameters"])
    return {"candidate_id": candidate["id"], "state_sha256": candidate["state_sha256"], "phase": phase, "scores": scores}


def build_selection(fixture=None):
    fixture = load_fixture() if fixture is None else fixture
    # Public entry remains locked to the exact approved fixture, even for callers.
    if canonical(fixture) != canonical(load_fixture()):
        raise ValueError("Selection requires the approved fixture")
    base = vector(fixture["base"]["values"])
    sources = {m["id"]: vector(m["values"]) for m in fixture["source_models"]}
    names = fixture["protocol"]["source_ids"]
    deltas = [subtract(sources[n], base) for n in names]
    candidates, evaluations = {}, []
    metric_map = {}

    def register(candidate):
        name = candidate["id"]
        if name in candidates:
            raise ValueError("Duplicate candidate")
        candidates[name] = candidate
        result = score(candidate, fixture, "validation")
        evaluations.append(result)
        metric_map[name] = result
        return candidate

    for name, values in [("base", base), *sources.items()]:
        register(make_candidate(fixture, name, values, members=[name], recipe={"method": "given_hand_constructed_fixture"}))
    register(make_candidate(fixture, "uniform", mean(list(sources.values())), members=names, recipe={"method": "complete_parameter_average", "weights": ["1/3"]*3}))
    register(make_candidate(fixture, "logit-ensemble", members=names, recipe={"method": "mean_logits_then_softmax"}, ensemble=list(sources.values())))

    ordered = sorted(names, key=lambda n: (-q(metric_map[n]["scores"]["target"]["macro_accuracy"]), n))
    accepted = [ordered[0]]
    current_score_id = ordered[0]
    greedy_steps = []
    for step, next_name in enumerate(ordered[1:], 1):
        proposed_members = accepted + [next_name]
        proposal = register(make_candidate(fixture, f"greedy-proposal-{step}", mean([sources[n] for n in proposed_members]), members=proposed_members, recipe={"method": "greedy_complete_member_average", "previous_member_count": len(accepted), "incoming": next_name}))
        previous = q(metric_map[current_score_id]["scores"]["target"]["macro_accuracy"])
        proposed = q(metric_map[proposal["id"]]["scores"]["target"]["macro_accuracy"])
        take = proposed > previous
        greedy_steps.append({"candidate_id": proposal["id"], "members_before": list(accepted), "proposed_members": proposed_members, "previous_score_id": current_score_id, "previous_macro_accuracy": str(previous), "proposed_macro_accuracy": str(proposed), "accepted": take})
        if take:
            accepted = proposed_members
            current_score_id = proposal["id"]
    greedy = make_candidate(fixture, "greedy", mean([sources[n] for n in accepted]), members=accepted, recipe={"method": "greedy_strict_validation_accuracy", "source_order": ordered, "validation_score_alias": current_score_id})
    candidates["greedy"] = greedy
    metric_map["greedy"] = metric_map[current_score_id]

    for lam, suffix in (("1/3", "1of3"), ("1/2", "1of2"), ("1", "1")):
        values = task_arithmetic(base, list(sources.values()), lam)
        register(make_candidate(fixture, f"ta-{suffix}", values, members=names, recipe={"method": "sum_task_deltas", "lambda": lam}))
    for keep, keep_id in (("1/3", "1of3"), ("2/3", "2of3"), ("1", "1")):
        update, trace = ties(deltas, keep)
        for lam, lam_id in (("1/2", "1of2"), ("1", "1")):
            register(make_candidate(fixture, f"ties-keep{keep_id}-lambda{lam_id}", add_delta(base, update, lam), members=names, recipe={"method": "exact_global_trim_zero_tie_disjoint_mean", "lambda": lam, "trace": trace}))

    dare_rows = []
    for seed in fixture["protocol"]["dare_seeds"]:
        masks = [mask_for(seed, n) for n in names]
        masked_deltas = [dare(delta, "1/2", mask) for delta, mask in zip(deltas, masks)]
        dare_rows.append({"seed": seed, "source_ids": names, "keep_masks": masks, "scaled_deltas": [serial(d) for d in masked_deltas]})
    for row in dare_rows:
        summed = tuple(sum(col, Fraction(0)) for col in zip(*(vector(v) for v in row["scaled_deltas"])))
        register(make_candidate(fixture, f"dare-ta-seed{row['seed']}", add_delta(base, summed, "1/3"), members=names, recipe={"method": "paper_dare_then_task_arithmetic", "drop": "1/2", "lambda": "1/3", "mask_record": row}))
    for row in dare_rows:
        update, columns = disjoint_mean(row["scaled_deltas"])
        register(make_candidate(fixture, f"dare-ties-seed{row['seed']}", add_delta(base, update), members=names, recipe={"method": "paper_dare_then_disjoint_mean_no_extra_trim", "drop": "1/2", "lambda": "1", "mask_record": row, "columns": columns}))
    if len(evaluations) != 25:
        raise RuntimeError("Fixed evaluation budget changed")

    pool = fixture["protocol"]["selection_order"]
    threshold = q(metric_map["base"]["scores"]["retention"]["accuracy"])-Fraction(1, 8)
    choices = []
    for name in pool:
        result = metric_map[name]
        choices.append({"candidate_id": name, "validation_score_alias": result["candidate_id"], "target_macro_accuracy": result["scores"]["target"]["macro_accuracy"], "retention_accuracy": result["scores"]["retention"]["accuracy"], "eligible": q(result["scores"]["retention"]["accuracy"]) >= threshold})
    eligible = [r for r in choices if r["eligible"]]
    if not eligible:
        raise RuntimeError("Base fallback was lost")
    selected = max(eligible, key=lambda r: q(r["target_macro_accuracy"]))["candidate_id"]
    return {"schema": "lab57-selection-v1", "design_input_status": fixture["status"], "execution_status": "validation_only_completed", "fixture_sha256": FIXTURE_SHA, "base_identity_sha256": fixture["base_identity_sha256"], "source_identities": source_identities(), "source_models": fixture["source_models"], "source_deltas": [serial(d) for d in deltas], "candidate_models": candidates, "validation_evaluations": evaluations, "greedy": {"source_order": ordered, "steps": greedy_steps, "final_members": accepted, "score_alias": current_score_id}, "selection": {"candidate_order": pool, "retention_threshold": str(threshold), "tie_break": "first in predeclared candidate_order", "choices": choices, "selected_id": selected, "selected_state_sha256": candidates[selected]["state_sha256"]}, "counts": {"validation_candidate_records": 25, "named_selectable_candidates": 17, "validation_row_records": 800, "single_model_forward_calls": 864, "holdout_row_records": 0}, "limits": ["Hand-constructed numeric model; no training, tokenizer, or language ability claim.", "Synthetic generating rules were public to the author. Deferred evaluation is not author-blind measurement.", "Seeds 5702-5704 are validation variability only, excluded from model selection and holdout suite."]}


def validate_selection(selection):
    compare(build_selection(), selection, "selection")


def holdout_payload(selection, gate, gate_sha256, selection_sha256):
    fixture = load_fixture()
    if gate["selection_sha256"] != selection_sha256 or gate["fixture_sha256"] != FIXTURE_SHA:
        raise ValueError("Gate identity mismatch")
    suite = fixture["protocol"]["heldout_comparison_names"]
    if gate["suite"] != suite or gate["selected_id"] != selection["selection"]["selected_id"]:
        raise ValueError("Gate candidate/suite mismatch")
    expected_gate_keys = {"schema", "state", "created_utc", "selection_sha256", "fixture_sha256", "source_identities", "selected_id", "selected_state_sha256", "suite"}
    if set(gate) != expected_gate_keys or gate["schema"] != "lab57-before-holdout-v1" or gate["state"] != "started_before_holdout_forward":
        raise ValueError("Missing or changed pre-evaluation gate")
    compare(source_identities(), gate["source_identities"], "gate.source_identities")
    if gate["selected_state_sha256"] != selection["selection"]["selected_state_sha256"]:
        raise ValueError("Gate selected-state mismatch")
    if not isinstance(gate["created_utc"], str) or not gate["created_utc"]:
        raise ValueError("Missing gate timestamp")
    results = []
    for name in suite:
        actual_id = selection["selection"]["selected_id"] if name == "validation-selected" else name
        candidate = selection["candidate_models"][actual_id]
        result = score(candidate, fixture, "holdout")
        results.append({"comparison_name": name, "resolved_candidate_id": actual_id, **result})
    return {"schema": "lab57-holdout-v1", "execution_status": "fixed_suite_completed", "fixture_sha256": FIXTURE_SHA, "selection_sha256": selection_sha256, "gate_sha256": gate_sha256, "source_identities": source_identities(), "suite": suite, "selected_id": selection["selection"]["selected_id"], "results": results, "counts": {"named_comparison_items": 12, "holdout_row_records": 384, "single_model_forward_calls": 448}, "interpretation": "All predeclared comparisons retained, including repeated parameter identities and failures; no post-holdout selection. This is synthetic mechanism evidence, not LLM quality."}
