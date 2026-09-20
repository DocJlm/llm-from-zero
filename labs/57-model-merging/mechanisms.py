"""Original exact-rational merging examples; no neural-network framework required."""
from __future__ import annotations

from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re

LAB = Path(__file__).resolve().parent
FIXTURE_SHA = "69c1a10f927ed068d09b71b19804308a66cefdf32ed4ee8e98fcdaafa530fe54"
COORDINATES = ("W00", "W01", "W10", "W11", "h_bias0", "h_bias1", "v0", "v1", "out_bias")


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def q(value):
    if isinstance(value, Fraction):
        return value
    if type(value) is int:
        return Fraction(value)
    if not isinstance(value, str) or not re.fullmatch(r"-?\d+(?:/[1-9]\d*)?", value):
        raise ValueError("Expected an integer or finite rational string")
    return Fraction(value)


def vector(values):
    if not isinstance(values, (list, tuple)) or not values:
        raise ValueError("A nonempty vector is required")
    return tuple(q(v) for v in values)


def serial(values):
    return [str(q(v)) for v in values]


def same_size(vectors):
    if not vectors or not vectors[0] or any(len(v) != len(vectors[0]) for v in vectors):
        raise ValueError("Vectors must be nonempty and have exactly matching dimensions")


def validate_models(fixture):
    definition, base = fixture["model_definition"], fixture["base"]
    if tuple(definition["coordinate_order"]) != COORDINATES:
        raise ValueError("Coordinate semantics changed")
    if base["id"] != "base" or fixture["base_identity_sha256"] != digest(base):
        raise ValueError("Invalid base identity")
    models = [base, *fixture["source_models"]]
    if [m["id"] for m in models] != ["base", "a", "b", "c"]:
        raise ValueError("Expected fixed base/a/b/c IDs")
    for model in models:
        if model["schema"] != "lab57-model-fixture-v1" or model["training_performed"] is not False:
            raise ValueError("Unexpected provenance")
        if model["model_definition_sha256"] != digest(definition):
            raise ValueError("Model definition identity mismatch")
        if tuple(model["coordinate_order"]) != COORDINATES or len(model["values"]) != 9:
            raise ValueError("Model coordinates/shape mismatch")
        vector(model["values"])
        if model["id"] != "base" and model["base_identity_sha256"] != digest(base):
            raise ValueError("Source has a different base identity")


def load_fixture(path=None):
    path = Path(path) if path is not None else LAB / "fixture.json"
    if file_sha(path) != FIXTURE_SHA:
        raise ValueError("Fixture differs from the approved input bytes")
    fixture = json.loads(path.read_text(encoding="utf-8"))
    validate_models(fixture)
    seen_ids, seen_pairs = set(), set()
    for name, dataset in fixture["datasets"].items():
        rows = dataset["rows"]
        if len(rows) != 16:
            raise ValueError("Unexpected split size")
        for row in rows:
            pair = vector(row["x"])
            if row["id"] in seen_ids or pair in seen_pairs or len(pair) != 2:
                raise ValueError("Overlapping IDs/coordinates or wrong input shape")
            seen_ids.add(row["id"])
            seen_pairs.add(pair)
            if row["group"] != ("positive_x0" if pair[0] > 0 else "negative_x0"):
                raise ValueError("Unexpected group")
            if type(row["label"]) is not int or row["label"] not in (0, 1):
                raise ValueError("Invalid class")
        if sum(r["group"] == "positive_x0" for r in rows) != 8:
            raise ValueError("Unexpected group size")
    if len(seen_pairs) != 64:
        raise ValueError("Unexpected dataset identity")
    return fixture


def forward(parameters, x):
    p, x = vector(parameters), vector(x)
    if len(p) != 9 or len(x) != 2:
        raise ValueError("Expected nine parameters and two input coordinates")
    h0 = max(Fraction(0), p[0]*x[0] + p[1]*x[1] + p[4])
    h1 = max(Fraction(0), p[2]*x[0] + p[3]*x[1] + p[5])
    return p[6]*h0 + p[7]*h1 + p[8]


def probability_and_ce(margin, label):
    if type(label) is not int or label not in (0, 1):
        raise ValueError("Expected binary label")
    z = float(q(margin))
    if not math.isfinite(z):
        raise ValueError("Float metric conversion overflowed")
    prob = 1/(1+math.exp(-z)) if z >= 0 else math.exp(z)/(1+math.exp(z))
    ce = max(z, 0)-label*z+math.log1p(math.exp(-abs(z)))
    return prob, ce


def evaluate(parameters, rows, ensemble=None):
    if not rows:
        raise ValueError("Empty evaluation")
    result = []
    for row in rows:
        if ensemble is None:
            z = forward(parameters, row["x"])
        else:
            if not ensemble:
                raise ValueError("Empty ensemble")
            z = sum((forward(p, row["x"]) for p in ensemble), Fraction(0))/len(ensemble)
        pred = int(z > 0)
        prob, ce = probability_and_ce(z, row["label"])
        result.append({"id": row["id"], "group": row["group"], "x": row["x"], "label": row["label"], "logits": ["0", str(z)], "probability_class1": prob, "prediction": pred, "correct": pred == row["label"], "cross_entropy": ce})
    groups = {}
    for group in sorted({r["group"] for r in result}):
        subset = [r for r in result if r["group"] == group]
        correct = sum(r["correct"] for r in subset)
        groups[group] = {"count": len(subset), "correct": correct, "accuracy": str(Fraction(correct, len(subset))), "mean_cross_entropy": math.fsum(r["cross_entropy"] for r in subset)/len(subset)}
    correct = sum(r["correct"] for r in result)
    return {"count": len(result), "correct": correct, "accuracy": str(Fraction(correct, len(result))), "macro_accuracy": str(sum((q(g["accuracy"]) for g in groups.values()), Fraction(0))/len(groups)), "mean_cross_entropy": math.fsum(r["cross_entropy"] for r in result)/len(result), "groups": groups, "rows": result}


def mean(vectors):
    vectors = [vector(v) for v in vectors]
    same_size(vectors)
    return tuple(sum(col, Fraction(0))/len(vectors) for col in zip(*vectors))


def subtract(a, b):
    a, b = vector(a), vector(b)
    same_size([a, b])
    return tuple(x-y for x, y in zip(a, b))


def add_delta(base, delta, scale=1):
    base, delta, scale = vector(base), vector(delta), q(scale)
    same_size([base, delta])
    return tuple(b+scale*d for b, d in zip(base, delta))


def task_arithmetic(base, sources, scale):
    changes = [subtract(source, base) for source in sources]
    same_size(changes)
    summed = tuple(sum(col, Fraction(0)) for col in zip(*changes))
    return add_delta(base, summed, scale)


def trim(delta, keep):
    delta, keep = vector(delta), q(keep)
    if not 0 <= keep <= 1:
        raise ValueError("keep must be in [0,1]")
    count = (len(delta)*keep.numerator)//keep.denominator
    chosen = set(sorted(range(len(delta)), key=lambda i: (-abs(delta[i]), i))[:count])
    mask = [int(i in chosen) for i in range(len(delta))]
    return tuple(v*m for v, m in zip(delta, mask)), mask


def disjoint_mean(deltas):
    deltas = [vector(v) for v in deltas]
    same_size(deltas)
    result, columns = [], []
    for index, values in enumerate(zip(*deltas)):
        mass = sum(values, Fraction(0))
        sign = int(mass > 0)-int(mass < 0)
        accepted = [i for i, v in enumerate(values) if (v*sign > 0 and sign != 0)]
        value = sum((values[i] for i in accepted), Fraction(0))/len(accepted) if accepted else Fraction(0)
        result.append(value)
        columns.append({"coordinate_index": index, "mass": str(mass), "elected_sign": sign, "accepted_source_indices": accepted, "denominator": len(accepted), "result": str(value)})
    return tuple(result), columns


def ties(deltas, keep):
    trimmed, masks = [], []
    for delta in deltas:
        values, mask = trim(delta, keep)
        trimmed.append(values)
        masks.append(mask)
    merged, columns = disjoint_mean(trimmed)
    return merged, {"keep": str(q(keep)), "trim_masks": masks, "trimmed_deltas": [serial(v) for v in trimmed], "columns": columns}


def dare(delta, drop, keep_mask):
    delta, drop = vector(delta), q(drop)
    if not 0 <= drop < 1:
        raise ValueError("DARE drop probability must be in [0,1)")
    if len(delta) != len(keep_mask) or any(type(b) is not int or b not in (0, 1) for b in keep_mask):
        raise ValueError("Invalid keep mask")
    if drop == 0 and any(b != 1 for b in keep_mask):
        raise ValueError("At drop=0 every coordinate must be kept")
    return tuple(v*m/(1-drop) for v, m in zip(delta, keep_mask))


def mask_for(seed, source_id):
    if type(seed) is not int or source_id not in ("a", "b", "c"):
        raise ValueError("Invalid seed/source ID")
    result = []
    for coordinate in COORDINATES:
        key = f"lab57-dare-v1|{seed}|{source_id}|{coordinate}".encode("utf-8")
        value = int.from_bytes(hashlib.sha256(key).digest()[:8], "big")
        result.append(int(value < 2**63))
    return result
