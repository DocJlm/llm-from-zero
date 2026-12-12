"""Recompute the document rankings from the recorded factors, using only Python's standard library."""
import argparse
from hashlib import sha256
import json
from math import fsum, isclose, sqrt
from pathlib import Path
from struct import pack


def dot(first, second):
    return fsum(x * y for x, y in zip(first, second, strict=True))


def cosine(first, second):
    denom = sqrt(dot(first, first) * dot(second, second))
    if denom < 1e-12:
        raise ValueError("Zero projection")
    score = min(1.0, max(-1.0, dot(first, second) / denom))
    nearest = round(score)
    return float(nearest) if abs(score - nearest) < 1e-12 else score


def compare(actual, expected):
    if not isclose(actual, expected, abs_tol=1e-11, rel_tol=1e-11):
        raise ValueError(f"Value changed: {actual} vs {expected}")


def replay(data):
    matrix = data["counts"]
    left, values, right = data["left"], data["singular_values"], data["right_t"]
    names = data["documents"]
    query = [data["words"].count(term) for term in data["terms"]]
    if len(matrix) != 12 or len(names) != 9 or len(data["runs"]) != 9:
        raise ValueError("Expected 12 terms, nine documents and nine ranks")
    axes = list(zip(*left, strict=True))
    for basis in (axes, right):
        for i, row in enumerate(basis):
            for j, other in enumerate(basis):
                compare(dot(row, other), float(i == j))
    for j, column in enumerate(zip(*matrix, strict=True)):
        compare(dot(column, query), data["overlap"][j])
        for i, axis in enumerate(axes):
            compare(dot(axis, column), right[i][j] * values[i])

    scores = []
    for k, observed in enumerate(data["runs"], start=1):
        compare(k, observed["rank"])
        projected = [dot(axis, query) for axis in axes[:k]]
        documents = [[dot(axis, col) for axis in axes[:k]] for col in zip(*matrix, strict=True)]
        product = [[dot(row[:k], doc) for doc in documents] for row in left]
        error = sqrt(fsum((product[i][j] - matrix[i][j])**2 for i in range(12) for j in range(9)))
        compare(error, observed["error"])
        if k == 2:
            compare(product[10][2], data["graph_c3"])
            rounded = b"".join(pack("<h", round(v * 100)) for row in product for v in row)
            if sha256(rounded).hexdigest() != data["rounded_product_sha256"]:
                raise ValueError("Printed matrix check failed")
        row = [cosine(projected, doc) for doc in documents]
        unscaled = [value / values[i] for i, value in enumerate(projected)]
        for j, (score, expected) in enumerate(zip(row, observed["scores"], strict=True)):
            compare(score, expected)
            compare(cosine(unscaled, [axis[j] for axis in right[:k]]), observed["unscaled"][j])
        if [name for name, score in zip(names, row) if score >= 0.9] != observed["above_090"]:
            raise ValueError(f"Rank {k} selection changed")
        scores.append(row)
    return scores


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rank", type=int, choices=range(1, 10), default=2)
    parser.add_argument("--threshold", type=float, default=0.9)
    parser.add_argument("--input", type=Path, default=Path(__file__).with_name("observed.json"))
    args = parser.parse_args()
    if not -1 <= args.threshold <= 1:
        parser.error("threshold must be in [-1, 1]")
    result = json.loads(args.input.read_bytes())
    scores = replay(result)[args.rank - 1]
    for name, score in zip(result["documents"], scores, strict=True):
        print(f"{name}  {score: .6f}  {'yes' if score >= args.threshold else '-'}")
