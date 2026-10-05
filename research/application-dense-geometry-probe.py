"""Evaluate fixed hand vectors, not text embeddings or model quality."""
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "research/inputs/application-dense-geometry-v1.json"
OUTPUT = ROOT / "research/results/application-dense-geometry-v1.json"


def vector(values):
    if not values or any(type(x) not in (int, float) or not math.isfinite(x) for x in values):
        raise ValueError("finite_nonempty_vector_required")
    return values


def pair(x, y):
    vector(x)
    vector(y)
    if len(x) != len(y):
        raise ValueError("dimension_mismatch")


def dot(x, y):
    pair(x, y)
    return math.fsum(a * b for a, b in zip(x, y))


def l2sq(x, y):
    pair(x, y)
    return math.fsum((a - b) ** 2 for a, b in zip(x, y))


def normalize(x):
    vector(x)
    norm = math.hypot(*x)
    if norm == 0:
        raise ValueError("zero_vector")
    return [a / norm for a in x]


def cosine(x, y):
    return dot(normalize(x), normalize(y))


def rotate(matrix, x):
    return [dot(row, x) for row in matrix]


def masked_mean(states, mask):
    if len(states) != len(mask) or not mask or any(type(x) is not int or x not in (0, 1) for x in mask):
        raise ValueError("invalid_mask")
    denominator = sum(mask)
    if denominator == 0:
        raise ValueError("all_zero_mask")
    for row in states:
        pair(states[0], row)
    return [math.fsum(row[j] * m for row, m in zip(states, mask)) / denominator
            for j in range(len(states[0]))]


def rank(rows, key, descending=True):
    return [row["id"] for row in sorted(rows, key=lambda row: (
        -row[key] if descending else row[key], row["id"]))]


def main():
    raw = INPUT.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == "cdee118ea0f552c0362f519ffce9a2e46e5a78f97df764ff9fe8316944f53c31", "Frozen input changed"
    data = json.loads(raw)
    assert data["schema"] == "application-dense-geometry-v1"
    ref = data["hand_reference"]
    q = data["query"]
    tolerance = data["absolute_tolerance"]
    q_unit = normalize(q)
    q_rotated = rotate(data["rotation"], q)
    rows = []
    for document in data["documents"]:
        d = document["vector"]
        d_unit = normalize(d)
        d_rotated = rotate(data["rotation"], d)
        raw_dot, raw_distance = dot(q, d), l2sq(q, d)
        unit_dot, unit_distance = dot(q_unit, d_unit), l2sq(q_unit, d_unit)
        common_cosine = cosine(q_rotated, d_rotated)
        row = {"id": document["id"], "vector": d, "norm": math.hypot(*d), "unit_vector": d_unit,
               "raw_dot": raw_dot, "raw_l2_squared": raw_distance, "cosine": cosine(q, d),
               "unit_dot": unit_dot, "unit_l2_squared": unit_distance,
               "identity_residual": unit_distance - (2 - 2 * unit_dot),
               "scaled_query_dot": dot([x * data["query_scale"] for x in q], d),
               "common_rotation_cosine": common_cosine, "common_rotation_l2_squared": l2sq(q_rotated, d_rotated),
               "query_only_rotation_cosine": cosine(q_rotated, d)}
        assert raw_dot == ref["raw_dot"][row["id"]]
        assert raw_distance == ref["raw_l2_squared"][row["id"]]
        assert abs(row["identity_residual"]) <= tolerance
        assert abs(row["cosine"] - unit_dot) <= tolerance
        assert abs(common_cosine - row["cosine"]) <= tolerance
        assert row["common_rotation_l2_squared"] == raw_distance
        assert row["scaled_query_dot"] == data["query_scale"] * raw_dot
        rows.append(row)
    ranks = {
        "raw_dot_rank": rank(rows, "raw_dot"),
        "raw_l2_squared_rank": rank(rows, "raw_l2_squared", False),
        "cosine_rank": rank(rows, "cosine"),
        "query_only_rotation_cosine_rank": rank(rows, "query_only_rotation_cosine"),
        "unit_l2_squared_rank": rank(rows, "unit_l2_squared", False),
        "scaled_query_dot_rank": rank(rows, "scaled_query_dot")}
    for name in ["raw_dot_rank", "raw_l2_squared_rank", "cosine_rank", "query_only_rotation_cosine_rank"]:
        assert ranks[name] == ref[name]
    assert ranks["unit_l2_squared_rank"] == ranks["cosine_rank"]
    assert ranks["scaled_query_dot_rank"] == ranks["raw_dot_rank"]
    masked = masked_mean(data["hidden_states"], data["attention_mask"])
    unmasked = masked_mean(data["hidden_states"], [1] * len(data["hidden_states"]))
    assert masked == ref["masked_mean"]
    assert all(abs(a - n / d) <= tolerance for a, (n, d) in zip(unmasked, ref["unmasked_mean_rational"]))
    assert data["hidden_states"][0] == ref["cls"]
    losses = []
    for tau in data["temperatures"]:
        scores = data["toy_training_scores"]
        scaled = [s / tau for s in scores]
        maximum = max(scaled)
        exponentials = [math.exp(s - maximum) for s in scaled]
        total = math.fsum(exponentials)
        probabilities = [x / total for x in exponentials]
        pos = data["positive_index"]
        nll = math.log(total) - (scaled[pos] - maximum)
        hand_expression = math.log1p(math.exp(-1 / tau) + math.exp(-2 / tau))
        assert abs(nll - hand_expression) <= tolerance
        assert abs(math.fsum(probabilities) - 1) <= tolerance
        losses.append({"temperature": tau, "candidate_softmax": probabilities, "nll": nll,
                       "hand_expression": hand_expression,
                       "gradient_wrt_scores": [(p - int(i == pos)) / tau for i, p in enumerate(probabilities)]})
    triplet = ref["triplet_margin_1"]
    hinge = max(0, 1 - triplet["positive_similarity"] + triplet["negative_similarity"])
    assert hinge == triplet["expected_hinge"]
    bad_cases = {
        "zero_vector_cosine": lambda: cosine(q, [0, 0]),
        "dimension_mismatch": lambda: dot(q, [1]),
        "nan_component": lambda: normalize([math.nan, 1]),
        "infinite_component": lambda: normalize([math.inf, 1]),
        "all_zero_pooling_mask": lambda: masked_mean(data["hidden_states"], [0, 0, 0])}
    assert set(bad_cases) == set(data["required_rejections"])
    rejections = {}
    for name, operation in bad_cases.items():
        try:
            operation()
        except ValueError as error:
            rejections[name] = str(error)
        else:
            raise AssertionError(f"Required rejection missing: {name}")
    report = {"scope": data["scope"], "input_freeze_commit": "3d0d1e0",
              "input": {"path": INPUT.relative_to(ROOT).as_posix(), "bytes": len(raw),
                        "sha256": hashlib.sha256(raw).hexdigest()},
              "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "python": sys.version, "run_utc": datetime.now(timezone.utc).isoformat(),
              "rows": rows, "ranks": ranks, "masked_mean": masked, "unmasked_mean": unmasked,
              "cls": data["hidden_states"][0], "toy_losses": losses, "triplet_hinge": hinge,
              "rejections": rejections, "checks_passed": True, "model_or_training_executed": False}
    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open("xb") as stream:
        stream.write((json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8"))
    print(json.dumps({"output": OUTPUT.relative_to(ROOT).as_posix(), "checks_passed": True,
                      "ranks": ranks, "rejection_cases": len(rejections),
                      "model_or_training_executed": False}, ensure_ascii=False))


if __name__ == "__main__":
    main()
