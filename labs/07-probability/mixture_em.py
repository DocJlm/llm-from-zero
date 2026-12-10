"""Fit two one-dimensional Gaussian components to six fictional completion times."""
import argparse
import json
import math

TIMES = (1, 2, 2, 3, 8, 9)
MIN_VARIANCE = 0.25


def expectation(xs, weights, means, variances):
    responsibilities = []
    log_likelihood = 0.0
    for x in xs:
        scores = [
            math.log(weight) - 0.5 * (math.log(2 * math.pi * variance) + (x - mean)**2 / variance)
            for weight, mean, variance in zip(weights, means, variances)
        ]
        shift = max(scores)
        terms = [math.exp(s - shift) for s in scores]
        total = sum(terms)
        responsibilities.append([v / total for v in terms])
        log_likelihood += shift + math.log(total)
    return responsibilities, log_likelihood


def maximization(xs, responsibilities, cap):
    columns = list(zip(*responsibilities))
    counts = [sum(column) for column in columns]
    means = [sum(r*x for r,x in zip(column,xs)) / count for column,count in zip(columns,counts)]
    variances = [
        max(MIN_VARIANCE, sum(r*(x-mean)**2 for r,x in zip(column,xs)) / count)
        for column, count, mean in zip(columns,counts,means)
    ]
    first_weight = min(cap, counts[0] / len(xs))
    return [first_weight, 1-first_weight], means, variances


def fit(case, max_steps):
    cap = 1.0 if case == "free" else 0.6
    weights = [0.5, 0.5]
    means = [4.0, 4.0] if case == "together" else [2.0, 8.0]
    variances = [1.0, 1.0]
    assignments, likelihood = expectation(TIMES, weights, means, variances)
    history = [likelihood]
    initial = assignments
    stop = "max_steps"
    for _ in range(max_steps):
        weights, means, variances = maximization(TIMES, assignments, cap)
        assignments, updated = expectation(TIMES, weights, means, variances)
        gain = updated - likelihood
        threshold = 1e-9 * (1 + abs(likelihood))
        if gain < -1e-12 * (1 + abs(likelihood)):
            raise ArithmeticError("观测对数似然下降超出舍入误差")
        history.append(updated)
        likelihood = updated
        if abs(gain) <= threshold:
            stop = "tolerance"
            break
    return dict(times=TIMES, cap=cap, min_variance=MIN_VARIANCE, weights=weights, means=means,
                variances=variances, initial_responsibilities=initial, responsibilities=assignments,
                log_likelihoods=history, iterations=len(history)-1, stop=stop)


def main():
    parser = argparse.ArgumentParser(description="从六次用时比较无权重上界、带上界和相同初值")
    parser.add_argument("--case", choices=["capped", "free", "together"], default="capped")
    parser.add_argument("--steps", type=int, default=100)
    args = parser.parse_args()
    if args.steps < 1:
        parser.error("--steps 至少为 1")
    print(json.dumps(fit(args.case,args.steps), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
