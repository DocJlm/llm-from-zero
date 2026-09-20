"""Enumerate exact probability mass at one prefix; never draw random samples.

One fixed four-token teaching fixture, four accepted paths and sixteen rejected
transitions. This does not run a model, a multi-token decoder or a benchmark.
Only writes a new output file; see README.md for definitions and limitations.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import platform


def require(condition, message):
    if not condition:
        raise ValueError(message)


def value_record(value):
    value = Fraction(value)
    return {"exact": str(value), "decimal_display": float(value)}


def vector_record(tokens, values):
    return [dict(token=token, **value_record(value))
            for token, value in zip(tokens, values)]


def optional_record(value):
    return None if value is None else value_record(value)


def fractions(values):
    require(all(isinstance(value, str) for value in values),
            "Probability inputs must be exact fraction strings, not JSON floats")
    return [Fraction(value) for value in values]


def build_report(fixture, fixture_path):
    tokens = fixture["tokens"]
    p = fractions(fixture["target_p"])
    q = fractions(fixture["draft_q"])
    require(tokens == ["A", "B", "C", "D"], "This fixture uses exactly A/B/C/D")
    require(len(p) == len(q) == len(tokens), "Distribution lengths must match")
    require(all(value >= 0 for value in p + q), "Probabilities must be nonnegative")
    require(sum(p) == sum(q) == 1, "Each distribution must sum exactly to one")

    # These are joint masses of proposal + decision, not conditional rates.
    accept_given_proposal = []
    reject_given_proposal = []
    accepted_mass = []
    rejected_mass = []
    for target, draft in zip(p, q):
        if draft == 0:
            # The draft cannot propose this token. Never evaluate target / draft.
            accept_given_proposal.append(None)
            reject_given_proposal.append(None)
            accepted_mass.append(Fraction(0))
            rejected_mass.append(Fraction(0))
        else:
            accept = min(Fraction(1), target / draft)
            reject = Fraction(1) - accept
            accept_given_proposal.append(accept)
            reject_given_proposal.append(reject)
            accepted_mass.append(draft * accept)
            rejected_mass.append(draft * reject)

    acceptance_total = sum(accepted_mass, Fraction(0))
    rejection_total = sum(rejected_mass, Fraction(0))
    positive_difference = [max(target - draft, Fraction(0))
                           for target, draft in zip(p, q)]
    residual_normalizer = sum(positive_difference, Fraction(0))
    require(rejection_total == residual_normalizer,
            "Rejected mass must equal the positive-difference normalizer")
    if residual_normalizer == 0:
        # For normalized distributions this means p == q and no rejection occurs.
        # This branch is documented but not exercised by the fixed teaching case.
        require(rejection_total == 0 and p == q,
                "Zero residual mass must have no reachable rejection event")
        residual = None
        residual_status = "undefined_but_unneeded_because_rejection_has_zero_mass"
    else:
        residual = [value / residual_normalizer for value in positive_difference]
        require(sum(residual) == 1, "The residual distribution must sum to one")
        residual_status = "normalized_positive_difference"

    # Four accepted paths, including the two with zero probability.
    accepted_paths = []
    output_mass = [Fraction(0) for _ in tokens]
    for index, token in enumerate(tokens):
        accepted_paths.append({
            "kind": "draft_accepted", "draft_token": token, "output_token": token,
            "draft_probability": value_record(q[index]),
            "accept_probability_given_proposal": optional_record(accept_given_proposal[index]),
            "proposal_reachable": q[index] > 0,
            "conditional_probability_note": (
                "q=0: this proposal is unreachable; p/q was not evaluated"
                if q[index] == 0 else "Conditional on the draft proposing this token"
            ),
            "joint_probability": value_record(accepted_mass[index]),
        })
        output_mass[index] += accepted_mass[index]

    # Sixteen joint transitions: rejected draft token -> corrected output token.
    # Zero rows remain visible rather than silently dropping support edge cases.
    rejected_paths = []
    corrected_output_mass = [Fraction(0) for _ in tokens]
    transition_masses = []
    for proposed_index, proposed_token in enumerate(tokens):
        for output_index, output_token in enumerate(tokens):
            residual_probability = None if residual is None else residual[output_index]
            joint = (Fraction(0) if residual is None
                     else rejected_mass[proposed_index] * residual_probability)
            rejected_paths.append({
                "kind": "draft_rejected_then_corrected",
                "draft_token": proposed_token, "output_token": output_token,
                "draft_probability": value_record(q[proposed_index]),
                "reject_probability_given_proposal": optional_record(reject_given_proposal[proposed_index]),
                "rejected_proposal_joint_mass": value_record(rejected_mass[proposed_index]),
                "residual_output_probability": optional_record(residual_probability),
                "proposal_reachable": q[proposed_index] > 0,
                "joint_probability": value_record(joint),
            })
            transition_masses.append(joint)
            corrected_output_mass[output_index] += joint
            output_mass[output_index] += joint

    # Independent paper identities and fixed hand-derived oracle values.
    oracle = fixture["paper_oracle"]
    require(accepted_mass == [min(target, draft) for target, draft in zip(p, q)],
            "Accepted mass must equal min(p, q) token by token")
    require(rejected_mass == [draft - min(target, draft) for target, draft in zip(p, q)],
            "Rejected proposal mass must equal q - min(p, q)")
    require(accepted_mass == fractions(oracle["accepted_mass_by_token"]),
            "Accepted masses disagree with the fixed hand oracle")
    require(rejected_mass == fractions(oracle["rejected_mass_by_draft_token"]),
            "Rejected masses disagree with the fixed hand oracle")
    require(acceptance_total == Fraction(oracle["acceptance_mass"]),
            "Acceptance total disagrees with the fixed hand oracle")
    require(rejection_total == Fraction(oracle["rejection_mass"]),
            "Rejection total disagrees with the fixed hand oracle")
    require(residual == fractions(oracle["residual_distribution"]),
            "Residual distribution disagrees with the fixed hand oracle")
    require(len(accepted_paths) == 4 and len(rejected_paths) == 16,
            "This report must retain all twenty paths, including zero masses")
    require(sum(transition_masses) == rejection_total,
            "Sixteen rejected transitions must add up to total rejection mass")
    require(acceptance_total + sum(transition_masses) == 1,
            "All twenty paths must have total mass one")
    require(corrected_output_mass == positive_difference,
            "Correction must restore the missing positive mass token by token")
    require(output_mass == p == fractions(oracle["correct_output_distribution"]),
            "The path enumeration must return exactly the target distribution")

    # Same fixture, one aggregate counterexample. No second path enumeration.
    wrong_redraw_target = [accepted + rejection_total * target
                          for accepted, target in zip(accepted_mass, p)]
    require(wrong_redraw_target == fractions(oracle["wrong_redraw_target_output"]),
            "The wrong-target-redraw vector disagrees with its hand oracle")
    require(sum(wrong_redraw_target) == 1 and wrong_redraw_target != p,
            "Wrong redraw is normalized but does not preserve the target")

    return {
        "schema_version": 1,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(),
        "implementation_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "fixture_sha256": hashlib.sha256(fixture_path.read_bytes()).hexdigest(),
        "scope": "One fixed-prefix four-token teaching distribution; exact probability enumeration, not measured frequencies",
        "arithmetic": "Fraction; exact strings authoritative; decimal_display is not used in calculations",
        "convention": fixture["convention"],
        "target_p": vector_record(tokens, p),
        "draft_q": vector_record(tokens, q),
        "acceptance_mass": value_record(acceptance_total),
        "rejection_mass": value_record(rejection_total),
        "positive_difference": vector_record(tokens, positive_difference),
        "residual_normalizer": value_record(residual_normalizer),
        "residual_status": residual_status,
        "residual_distribution": None if residual is None else vector_record(tokens, residual),
        "accepted_paths": accepted_paths,
        "rejected_paths": rejected_paths,
        "accepted_output_mass": vector_record(tokens, accepted_mass),
        "corrected_output_mass": vector_record(tokens, corrected_output_mass),
        "output_distribution": vector_record(tokens, output_mass),
        "wrong_redraw_target": {
            "description": "Keep the same acceptance rule but redraw from p after rejection; aggregate calculation for this same fixture only",
            "output_distribution": vector_record(tokens, wrong_redraw_target),
            "difference_from_target": vector_record(tokens, [wrong - target for wrong, target in zip(wrong_redraw_target, p)]),
        },
        "execution_scope": {
            "distribution_cases": 1, "conditional_prefixes": 1, "tokens": len(tokens),
            "accepted_path_rows": len(accepted_paths), "rejected_transition_rows": len(rejected_paths),
            "total_path_rows": len(accepted_paths) + len(rejected_paths),
            "nonzero_path_rows": sum(mass > 0 for mass in accepted_mass + transition_masses),
            "wrong_variant_aggregate_vectors": 1,
            "random_draws": 0, "model_forwards": 0, "optimizer_steps": 0,
            "multi_token_decoding_runs": 0, "timing_benchmarks": 0,
        },
        "unexercised_branch": "Z=0 (p=q) is handled statically; this fixed fixture has Z=5/12 and does not execute that branch",
        "checks": "Explicit exact identities, twenty-path total, fixed hand oracle and wrong-redraw counterexample all passed",
        "sources": fixture["sources"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="New JSON report path; existing paths are never overwritten")
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        raise FileExistsError(f"Refusing to overwrite {args.output}")
    fixture_path = Path(__file__).with_name("fixture.json")
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    report = build_report(fixture, fixture_path)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")
    print(json.dumps({
        "report": str(args.output), "execution_scope": report["execution_scope"],
        "acceptance_mass": report["acceptance_mass"]["exact"],
        "rejection_mass": report["rejection_mass"]["exact"],
        "output_distribution": report["output_distribution"], "checks": report["checks"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
