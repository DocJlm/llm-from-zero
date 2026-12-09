"""One-dimensional Euler trajectories in a deliberately biased Gaussian velocity field."""
from fractions import Fraction
import json
import math

from a_playground import gaussian


def affine(steps):
    # Center at 2t. The Euler map sends z to slope*z + intercept in centered coordinates.
    slope, intercept = Fraction(1), Fraction(0)
    for i in range(steps):
        factor = 1 + Fraction(2*i - steps, (steps-i)**2 + i**2)
        slope *= factor
        intercept = factor*intercept + Fraction(1, 5*steps)
    return slope, intercept


def run():
    delta = math.sqrt(2)*math.log(1+math.sqrt(2))/5
    cases = []
    budgets = [4, 5, 8, 16, 64]
    starts = [k/2 for k in range(-4, 5)]
    for n in budgets:
        slope, offset = affine(n)
        for start in starts:
            reference = gaussian("euler", n, [start], [2.0], 0.2)
            exact = 2 + start
            computed = 2 + slope*Fraction(start) + offset
            total = float(computed - Fraction(exact))
            solver = total - delta
            assert reference["field_evaluations"] == reference["steps"] == n
            assert abs(float(computed)-reference["numerical_endpoint"][0]) < 2e-14
            for key, value in (("solver_error_vector", solver), ("given_field_bias_error_vector", delta),
                               ("endpoint_error_vector", total)):
                assert abs(reference[key][0] - value) < 2e-14
                assert abs(value) < 0.8
            cases.append(dict(start=start, steps=n, target=exact, biased_target=exact+delta,
                              numerical=float(computed), solver=solver, field=delta, total=total))
    assert len(cases) == 45
    return dict(starts=starts, budgets=budgets, mean=2, velocity_bias=0.2, cases=cases,
                checked_calls=sum(x["steps"] for x in cases), trained_models=0)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    print(json.dumps(run(), indent=2, allow_nan=False))
