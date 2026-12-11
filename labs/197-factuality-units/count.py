"""Lab197. Count manually graded claims. Every built-in answer is invented."""
import argparse
from collections import Counter
from fractions import Fraction
from itertools import combinations
import json
import re


def ratio(a, b):
    if not b:
        return None
    return {"counts": [a, b], "fraction": str(Fraction(a, b)),
            "percent": f"{100 * a / b:.3f}%"}


def tally(rows):
    """One item per expected answer. '?' ungraded, '-' no claims, else (wrong, total)."""
    n = h = e = c = missing = empty = 0
    per_answer = Fraction()
    for row in rows:
        if row == "?":
            missing += 1
        elif row == "-":
            empty += 1
        else:
            wrong, total = row
            if not 0 <= wrong <= total or total == 0:
                raise ValueError("Each answer needs 0 <= wrong <= total and total > 0")
            n += 1
            h += int(wrong > 0)
            c += total
            e += wrong
            per_answer += Fraction(wrong, total)
    return dict(expected=len(rows), ungraded=missing, no_claims=empty,
                coverage=ratio(n, len(rows)), affected=ratio(h, n),
                pooled=ratio(e, c), mean_of_rates=str(per_answer / n) if n else None)


def parse(spec):
    rows = []
    for part in spec.split(","):
        item = part.strip()
        if item in ("?", "-"):
            rows.append(item)
        elif re.fullmatch(r"[0-9]{1,6}/[0-9]{1,6}", item):
            rows.append(tuple(map(int, item.split("/"))))
        else:
            raise ValueError("Use wrong/total (up to six digits each), '-' or '?'")
    return rows


def construct(affected, errors_per_thousand_claims, width):
    # For 1,000 invented answers, display values are treated as exact targets.
    errors = errors_per_thousand_claims * width
    if not affected <= errors <= affected * width:
        raise ValueError(f"Cannot assign {errors} errors to {affected} affected answers of width {width}")
    base, extra = divmod(errors, affected)
    rows = ([(base + 1, width)] * extra + [(base, width)] * (affected - extra)
            + [(0, width)] * (1000 - affected))
    return dict(width=width, errors_per_answer=dict(sorted(Counter(w for w, _ in rows).items())),
                counts=tally(rows))


def feasible():
    out = Counter()
    for a in range(1, 21):
        for b in range(1, 21):
            if 54 <= 19 * a <= 54 * a and 63 <= 12 * b <= 63 * b:
                out["shorter" if b < a else "longer" if b > a else "same"] += 1
    return dict(out)


def overlap():
    ids = "ABCDEFGH"
    hist = Counter()
    examples = {}
    for first in combinations(ids, 3):
        for second in combinations(ids, 2):
            size = len(set(first) & set(second))
            hist[size] += 1
            examples.setdefault(size, ["".join(first), "".join(second)])
    return dict(pairs=sum(hist.values()), by_overlap=dict(sorted(hist.items())), examples=examples)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--rows", default="4/4,0/4,0/4,0/4", help="one wrong/total per answer")
    options.add_argument("--widths", type=int, nargs=2, choices=range(1, 21), metavar=("A", "B"))
    options.add_argument("--judges", action="store_true")
    args = parser.parse_args()
    try:
        if args.widths:
            output = dict(synthetic=True, A=construct(54, 19, args.widths[0]),
                          B=construct(63, 12, args.widths[1]), width_pairs=feasible())
        elif args.judges:
            output = overlap()
        else:
            output = tally(parse(args.rows))
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(output, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
