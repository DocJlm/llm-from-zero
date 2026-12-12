"""A single-slope model. Use exact fractions so small sign changes stay visible."""
from argparse import ArgumentParser
from fractions import Fraction as Q
import json
from pathlib import Path
import sys

TRAIN = (Q(0), Q(1), Q(2))
HELD_OUT = (Q(1, 2), Q(3, 2))
RATES = (Q(0), Q(1, 10), Q(1, 4), Q(2, 5))
STEPS = (0, 1, 2, 3, 10)
BETA = Q(1, 2)


def price(rate, sheets):
    return 1 + rate * sheets


def adapt(start, rate, alpha, steps):
    # Only the two-sheet receipt is available here.
    u = start
    for _ in range(steps):
        u -= alpha * 2 * (2 * u - price(rate, 2))
    return u


def query(start, rate, alpha, steps):
    prediction = adapt(start, rate, alpha, steps)
    return (prediction - price(rate, 1)) ** 2 * Q(1, 2)


def inspect(alpha, steps):
    start, rate = Q(0), Q(0)
    u = adapt(start, rate, alpha, steps)
    slope = (1 - 4 * alpha) ** steps
    first = u - price(rate, 1)
    full = first * slope
    h = Q(1, 100000)

    def score(w):
        return query(w, rate, alpha, steps)

    central = (score(start + h) - score(start - h)) / (2 * h)
    if central != full:
        raise ArithmeticError("the gradient does not match the forward calculation")
    result = dict(adapted=u, slope=slope, initial_loss=score(start), central=central)
    for label, grad in [("full", full), ("first", first)]:
        w = start - BETA * grad
        result[label] = dict(gradient=grad, start=w, adapted=adapt(w, rate, alpha, steps), loss=score(w))
    return result


def fit(rates, meta):
    # Each pair is (coefficient, intercept) in a residual coefficient*w + intercept.
    terms = []
    for m in rates:
        if meta:
            # Evaluate the affine adaptation map at 0 and 1 to read its slope.
            zero = adapt(Q(0), m, Q(2, 5), 1)
            one = adapt(Q(1), m, Q(2, 5), 1)
            terms.append((one - zero, zero - price(m, 1)))
        else:
            terms.extend((Q(x), -price(m, x)) for x in (2, 1))
    return -sum(a*b for a, b in terms) / sum(a*a for a, _ in terms)


def evaluate(start, rates):
    records = []
    for steps in STEPS:
        losses = [query(start, m, Q(2, 5), steps) for m in rates]
        records.append(dict(steps=steps, losses=losses, mean=sum(losses) / len(losses)))
    return dict(start=start, scores=records)


def report():
    starts = {key: fit(TRAIN, use_meta) for key, use_meta in [("pooled", False), ("meta", True)]}
    return dict(train=TRAIN, held_out=HELD_OUT, beta=BETA,
                grid=[dict(alpha=a, steps=n, **inspect(a, n)) for a in RATES for n in STEPS],
                held_out_results={k: evaluate(w, HELD_OUT) for k, w in starts.items()})


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--alpha", type=Q, choices=RATES)
    parser.add_argument("--steps", type=int, choices=STEPS)
    args = parser.parse_args()
    if (args.steps is None) != (args.alpha is None) or (args.check and args.steps is not None):
        parser.error("use --check alone or specify both --alpha and --steps")
    data = report() if args.steps is None else inspect(args.alpha, args.steps)
    raw = (json.dumps(data, default=str, indent=2) + "\n").encode()
    if args.check:
        ref = Path(__file__).with_name("observed.json").read_bytes().replace(b"\r\n", b"\n")
        if raw != ref:
            raise SystemExit("Mismatch in observed.json")
        print("OK: 20 pairs, 2 starts, 2 held-out shops, 5 step counts")
    else:
        sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    main()
