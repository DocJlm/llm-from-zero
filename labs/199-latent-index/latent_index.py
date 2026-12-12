"""Recalculate the nine-document LSI example of Deerwester et al. (1990), pp. 396–399, 405–406."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np


# Word counts transcribed by document from Table 2. The document titles are not needed.
TERMS = "human interface computer user system response time EPS survey trees graph minors".split()
COUNTS = {
    "c1": [1, 2, 3],
    "c2": [3, 4, 5, 6, 7, 9],
    "c3": [2, 4, 5, 8],
    "c4": [1, 5, 5, 8],
    "c5": [4, 6, 7],
    "m1": [10],
    "m2": [10, 11],
    "m3": [10, 11, 12],
    "m4": [9, 11, 12],
}
PRINTED_PRODUCT = "2f5da677b63fdc0d6a9e6580605a682c3b8580779904aa2c72fa3dbfa8c7c3c1"


def corpus():
    table = np.zeros((len(TERMS), len(COUNTS)), dtype=np.float64)
    for column, ids in enumerate(COUNTS.values()):
        for term_id in ids:
            table[term_id - 1, column] += 1
    return table


def encode(words):
    result = np.zeros(len(TERMS))
    for word in words:
        if word in TERMS:
            result[TERMS.index(word)] += 1
    return result


def cosines(query, documents):
    denominator = np.linalg.norm(query) * np.linalg.norm(documents, axis=1)
    if np.any(denominator < 1e-12):
        raise ValueError("Zero projection: cosine is undefined")
    scores = np.clip((documents @ query) / denominator, -1, 1)
    # Remove round-off at the exact endpoints used by the threshold slider.
    nearest = np.rint(scores)
    return np.where(np.abs(scores - nearest) < 1e-12, nearest + 0.0, scores)


def inspect_rank(matrix, query, left, values, right_t, rank):
    basis = left[:, :rank]
    scale = values[:rank]
    coordinates = right_t[:rank].T
    # Equation for a pseudo-document, p. 399. Apply the same scaling to both sides.
    folded = (query @ basis) / scale
    document_space = coordinates * scale
    projected = folded * scale
    scores = cosines(projected, document_space)
    reconstructed = basis @ document_space.T
    error = np.linalg.norm(matrix - reconstructed)
    np.testing.assert_allclose(error, np.linalg.norm(values[rank:]), atol=1e-12)
    np.testing.assert_allclose(document_space, matrix.T @ basis, atol=1e-12)
    np.testing.assert_allclose(scores, cosines(basis @ projected, reconstructed.T), atol=1e-12)

    # Reversing a singular axis on both sides cannot change the reconstructed cells or scores.
    sign = np.ones(rank)
    sign[-1] = -1
    np.testing.assert_allclose((basis * sign) @ (document_space * sign).T, reconstructed, atol=1e-12)
    np.testing.assert_allclose(cosines(projected * sign, document_space * sign), scores, atol=1e-12)
    return dict(rank=rank, error=float(error), scores=scores.tolist(),
                unscaled=cosines(folded, coordinates).tolist(),
                above_090=[doc for doc, score in zip(COUNTS, scores) if score >= 0.9])


def measure():
    matrix = corpus()
    words = ["human", "computer", "interaction"]
    query = encode(words)
    left, values, right_t = np.linalg.svd(matrix, full_matrices=False)
    # Orient the first two axes as in Figure 1. Other axes may be independently reflected.
    for axis, desired in enumerate([1, -1]):
        if left[0, axis] * desired < 0:
            left[:, axis] *= -1
            right_t[axis] *= -1
    np.testing.assert_allclose(left.T @ left, np.eye(9), atol=1e-12)
    np.testing.assert_allclose((left * values) @ right_t, matrix, atol=1e-12)
    product = (left[:, :2] * values[:2]) @ right_t[:2]
    # Independent transcription of the 108 printed entries, in hundredths, hashed in row order.
    signature = sha256(np.rint(product * 100).astype("<i2").tobytes()).hexdigest()
    if signature != PRINTED_PRODUCT:
        raise ValueError("Rank-two product differs from the printed hundredths on page 406")
    runs = [inspect_rank(matrix, query, left, values, right_t, k) for k in range(1, 10)]
    return dict(documents=list(COUNTS), terms=TERMS, words=words, counts=matrix.astype(int).tolist(),
                singular_values=values.tolist(), overlap=(query @ matrix).astype(int).tolist(),
                left=left.tolist(), right_t=right_t.tolist(), rounded_product_sha256=signature,
                graph_c3=float(product[10, 2]), negative_cells=int(np.sum(product < 0)), runs=runs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Save full-precision factors to a new JSON file")
    args = parser.parse_args()
    result = measure()
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(result, stream, indent=2, allow_nan=False)
            stream.write("\n")
    print("rank   error     cosine >= 0.90")
    for row in result["runs"]:
        print(f"{row['rank']:>4}  {row['error']:>8.5f}   {', '.join(row['above_090']) or '-'}")
    print(f"rank 2, graph x c3 = {result['graph_c3']:.8f}")
