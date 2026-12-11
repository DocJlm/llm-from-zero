"""Original CPU arithmetic for GLM-V curriculum reading; no model or upstream code."""
from __future__ import annotations

if not __debug__:
    raise SystemExit("Checks require assertions. Run without -O, -OO or PYTHONOPTIMIZE.")


import argparse
from fractions import Fraction as F
from itertools import product
import json
from math import ceil, comb
from pathlib import Path


def fraction(value):
    return {"exact": str(value), "decimal": float(value)}


def useful_probability(p, k):
    if not 0 <= p <= 1 or type(k) is not int or k < 1:
        raise ValueError("p must be in [0,1]; k must be a positive integer")
    return 1 - p**k - (1-p)**k


def enumerate_groups(p, k):
    mass = F(0)
    total_mass = F(0)
    count = 0
    for answers in product((0, 1), repeat=k):
        successes = sum(answers)
        weight = p**successes * (1-p)**(k-successes)
        total_mass += weight
        advantages = [F(answer) - F(successes, k) for answer in answers]
        assert sum(advantages) == 0
        mixed = 0 < successes < k
        assert any(advantages) == mixed
        if mixed:
            mass += weight
        count += 1
    assert total_mass == 1
    return mass, count


def binomial_tail(m, target, q):
    if m < 0 or target < 0 or not 0 <= q <= 1:
        raise ValueError("invalid binomial arguments")
    return sum((F(comb(m, n)) * q**n * (1-q)**(m-n)
                for n in range(target, m+1)), F(0))


def run(case):
    grid = []
    enumerated = 0
    for p_text in case["probabilities"]:
        p = F(p_text)
        for k in case["group_sizes"]:
            q = useful_probability(p, k)
            exact, count = enumerate_groups(p, k)
            assert q == exact
            enumerated += count
            grid.append({"p": str(p), "k": k, "useful_probability": fraction(q),
                         "enumerated_outcomes": count,
                         "expected_answers_per_useful_group": fraction(F(k)/q) if q else None})
    target = case["target_valid_groups"]
    q = F(case["example_valid_probability"])
    if type(target) is not int or target < 1 or not 0 < q < 1:
        raise ValueError("expected positive target and 0 < example_valid_probability < 1")
    m = ceil(F(target)/q)
    chance = binomial_tail(m, target, q)
    distribution = [F(comb(m, n))*q**n*(1-q)**(m-n) for n in range(m+1)]
    assert sum(distribution) == 1
    assert sum(n*v for n, v in enumerate(distribution)) == m*q
    assert 0 < chance < 1
    min_m_95 = next(n for n in range(target, 1000) if binomial_tail(n, target, q) >= F(95,100))
    assert binomial_tail(min_m_95-1, target, q) < F(95,100)
    oversampling = {"q": str(q), "target": target, "attempted_groups": m,
                    "expected_valid": fraction(m*q), "chance_at_least_target": fraction(chance),
                    "smallest_attempts_for_95_percent": min_m_95,
                    "chance_at_95_percent_budget": fraction(binomial_tail(min_m_95, target, q))}
    alpha = F(case["ema_alpha"])
    cap = F(case["expansion_cap"])
    ratio = F(case["initial_expansion"])
    if not (0 < alpha <= 1 and 1 <= ratio <= cap):
        raise ValueError("check ema_alpha, initial_expansion and expansion_cap")
    q_ema = 1/ratio
    trace = []
    for step, q_text in enumerate(case["observed_valid_fractions"], 1):
        observed = F(q_text)
        if not 0 <= observed <= 1:
            raise ValueError(f"observed_valid_fractions[{step-1}] must be in [0,1]")
        before = ratio
        # Explicit teaching fallback: cap the raw expansion BEFORE smoothing.
        raw = 1/observed if observed else None
        bounded = min(raw, cap) if raw is not None else cap
        ratio = alpha*bounded + (1-alpha)*ratio
        q_ema = alpha*observed + (1-alpha)*q_ema
        trace.append({"step": step, "observed_valid": str(observed),
                      "expansion_before": fraction(before),
                      "raw_expansion": fraction(raw) if raw is not None else None,
                      "raw_is_undefined": raw is None, "cap_used": raw is None or raw > cap,
                      "next_expansion_ema_of_capped_ratios": fraction(ratio),
                      "next_attempted_groups": ceil(target*ratio),
                      "inverse_of_ema_valid_fraction": fraction(1/q_ema)})
    assert trace[1]["next_expansion_ema_of_capped_ratios"]["exact"] == "3"
    assert trace[1]["inverse_of_ema_valid_fraction"]["exact"] == "8/3"
    assert trace[4]["raw_is_undefined"]
    domains = case["domain_probabilities"]
    k = case["domain_group_size"]
    values = {key: useful_probability(F(p), k) for key,p in domains.items()}
    total = sum(values.values())
    selected = [{"domain": key, "p": p, "attempt_share": str(F(1,len(domains))),
                 "useful_probability": fraction(values[key]),
                 "share_among_retained_in_expectation": fraction(values[key]/total)}
                for key,p in domains.items()]
    assert sum(values[key]/total for key in domains) == 1
    # An all-wrong group has zero variance too: a verifier that always fails is
    # observationally indistinguishable from an impossible question here.
    assert useful_probability(F(0), 4) == useful_probability(F(1), 4) == 0
    # Evaluation example: attempted denominators vs conditional success.
    evaluation = {"attempted": 200, "returned": 190, "correct_among_returned": 171,
                  "coverage": fraction(F(190,200)), "conditional_score": fraction(F(171,190)),
                  "all_attempts_lower_bound": fraction(F(171,200)),
                  "all_attempts_upper_bound": fraction(F(181,200)),
                  "failure_as_zero_is_an_explicit_policy": True}
    # DP/microbatch means must be weighted by actual contributing sample count.
    dp = {"rank_sums": [3, -1], "rank_counts": [3, 1],
          "global_sample_mean": fraction(F(2,4)),
          "unweighted_mean_of_rank_means": fraction((F(3,3)+F(-1,1))/2)}
    assert dp["global_sample_mean"] != dp["unweighted_mean_of_rank_means"]
    return {"schema": "glmv-curriculum-result-v1", "kind": "exact_cpu_arithmetic_not_model_training",
            "checks": {"probability_cases": len(grid), "enumerated_binary_outcomes": enumerated,
                       "all_exact_checks_passed": True},
            "probability_grid": grid, "oversampling": oversampling, "ema_trace": trace,
            "domain_selection": selected, "evaluation_denominators": evaluation,
            "sample_count_weighting": dp,
            "execution": {"language_model_forwards": 0, "backwards": 0, "sampling": 0,
                          "tokenizer_calls": 0, "gpu_calls": 0, "network_calls": 0,
                          "upstream_code_executed": False}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, default=Path(__file__).with_name("case-v1.json"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Output already exists. Choose a new file.")
    try:
        case = json.loads(args.case.read_bytes())
        result = run(case)
    except (ValueError, KeyError, TypeError, ZeroDivisionError) as exc:
        parser.error(str(exc))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+"\n"
    with args.out.open("x", encoding="utf-8") as stream:
        stream.write(text)
    print(json.dumps({"out": str(args.out), "checks": result["checks"],
                      "oversampling": result["oversampling"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
