"""Project four fictional pairs of counts onto the direction of greatest variance."""
import argparse
import json

import numpy as np


def describe(rows):
    x = np.asarray(rows, dtype=float)
    mean = x.mean(axis=0)
    centered = x - mean
    covariance = centered.T @ centered / len(x)
    eigenvalues, directions = np.linalg.eigh(covariance)
    axis = directions[:, -1]
    # Choose a display sign. The projection is identical for either sign.
    if axis[np.abs(axis).argmax()] < 0:
        axis = -axis
    scores = centered @ axis
    projector = np.outer(axis, axis)
    restored = mean + centered @ projector
    singular = np.linalg.svd(centered, compute_uv=False)
    residual = np.sum((x - restored) ** 2, axis=1)
    return {
        "rows": x.tolist(), "mean": mean.tolist(), "covariance": covariance.tolist(),
        "centered_rank": int(np.linalg.matrix_rank(centered)),
        "variances_descending": eigenvalues[::-1].tolist(), "singular_values": singular.tolist(),
        "first_direction": axis.tolist(), "scores": scores.tolist(), "projector": projector.tolist(),
        "reconstructed": restored.tolist(), "mean_squared_distance": float(residual.mean()),
    }


def main():
    parser = argparse.ArgumentParser(description="比较居中后的两个计数方向")
    parser.add_argument("--case", choices=["cards", "rescaled", "collinear"], default="cards")
    args = parser.parse_args()
    rows = np.array([[6,6],[2,2],[5,3],[3,5]], dtype=float)
    if args.case == "rescaled":
        rows[:,1] *= 10
    elif args.case == "collinear":
        rows = np.array([[1,1],[2,2],[3,3]], dtype=float)
    print(json.dumps(describe(rows), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
