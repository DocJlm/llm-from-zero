"""Exact arithmetic teaching example: one matrix, two quantization granularities.

Python standard library only. This is not a packed model format or a fast kernel.
The program never overwrites an existing report. See README.md for scope.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import platform


def encode(value, scale, zero, qmin, qmax):
    if scale <= 0:
        raise ValueError("scale必须为正")
    rounded = round(value / scale)
    return min(qmax, max(qmin, rounded + zero))


def decode(code, scale, zero):
    return scale * (code - zero)


def value_record(value):
    value = Fraction(value)
    return {"exact": str(value), "decimal_display": float(value)}


def vector_record(values):
    return [value_record(value) for value in values]


def matrix_record(rows):
    return [vector_record(row) for row in rows]


def matvec(weights, values):
    return [sum((a * b for a, b in zip(row, values)), Fraction(0))
            for row in weights]


def pack_unsigned_nibbles(codes, pad_code):
    if any(not 0 <= q <= 15 for q in [*codes, pad_code]):
        raise ValueError("Each unsigned nibble must be between 0 and 15")
    padded = list(codes)
    if len(padded) % 2:
        padded.append(pad_code)
    return bytes((padded[i] << 4) | padded[i + 1]
                 for i in range(0, len(padded), 2))


def quantize_matrix(weights, rowwise):
    groups = weights if rowwise else [[x for row in weights for x in row]]
    group_scales = []
    for group in groups:
        largest = max(map(abs, group))
        group_scales.append(largest / 7 if largest else Fraction(1))
    row_scales = group_scales if rowwise else group_scales * len(weights)
    codes = [[encode(x, scale, 0, -7, 7) for x in row]
             for row, scale in zip(weights, row_scales)]
    restored = [[decode(code, scale, 0) for code in row]
                for row, scale in zip(codes, row_scales)]
    errors = [[got - wanted for got, wanted in zip(row, original)]
              for row, original in zip(restored, weights)]
    mse = sum((e * e for row in errors for e in row), Fraction(0)) / 8
    return group_scales, codes, restored, errors, mse


def build_report(fixture, fixture_path):
    weights = [[Fraction(x) for x in row] for row in fixture["weights"]]
    if len(weights) != 2 or any(len(row) != 4 for row in weights):
        raise ValueError("This teaching fixture must have shape (2, 4)")
    inputs = [(item["name"], [Fraction(x) for x in item["values"]])
              for item in fixture["inputs"]]
    if len(inputs) != 2 or any(len(values) != 4 for _, values in inputs):
        raise ValueError("This teaching fixture requires exactly two length-4 inputs")
    contract = fixture["matrix_quantization"]
    if (contract["qmin"], contract["qmax"], contract["zero_point"], contract["paths"]) != (
            -7, 7, 0, ["per_tensor", "per_output_row"]):
        raise ValueError("The implementation is specific to the documented contract")

    baseline = [matvec(weights, values) for _, values in inputs]
    # Independent hand-derived expectations, not a second quantizer.
    assert baseline == [[Fraction(1), Fraction(-4)], [Fraction(1), Fraction(-4)]]
    expected_codes = [
        [[0, 0, -1, 1], [2, -4, 5, -7]],
        [[2, 4, -5, 7], [2, -4, 5, -7]],
    ]
    expected_outputs = [
        [[Fraction(0), Fraction(-32, 7)], [Fraction(8, 7), Fraction(-24, 7)]],
        [[Fraction(8, 7), Fraction(-32, 7)], [Fraction(1), Fraction(-24, 7)]],
    ]
    paths = []
    for index, (name, rowwise) in enumerate([("per_tensor", False), ("per_output_row", True)]):
        scales, codes, restored, errors, mse = quantize_matrix(weights, rowwise)
        outputs = [matvec(restored, values) for _, values in inputs]
        assert codes == expected_codes[index]
        assert outputs == expected_outputs[index]
        assert mse == [Fraction(383, 3136), Fraction(195, 3136)][index]
        assert all(abs(error) <= (scales[r] if rowwise else scales[0]) / 2
                   for r, row in enumerate(errors) for error in row)
        samples = []
        for (sample_name, values), wanted, actual in zip(inputs, baseline, outputs):
            output_error = [a - b for a, b in zip(actual, wanted)]
            samples.append({
                "name": sample_name,
                "input": vector_record(values),
                "output": vector_record(actual),
                "output_error": vector_record(output_error),
                "output_squared_error_sum": value_record(sum(e * e for e in output_error)),
            })
        paths.append({
            "name": name, "scales": vector_record(scales), "zero_point": 0,
            "codes": codes, "restored_weights": matrix_record(restored),
            "weight_errors": matrix_record(errors), "weight_mse": value_record(mse),
            "samples": samples,
        })

    scalar = fixture["affine_scalar_example"]
    values = [Fraction(x) for x in scalar["values"]]
    scale = Fraction(scalar["scale"])
    zero, qmin, qmax = (scalar[k] for k in ("zero_point", "qmin", "qmax"))
    scalar_rows = []
    for x in values + [Fraction(scalar["overflow_probe"])]:
        code = encode(x, scale, zero, qmin, qmax)
        restored = decode(code, scale, zero)
        scalar_rows.append({
            "original": value_record(x), "scaled": value_record(x / scale),
            "rounded_before_zero_point": round(x / scale),
            "unclipped_code": round(x / scale) + zero,
            "code": code, "restored": value_record(restored),
            "error": value_record(restored - x),
        })
    codes = [row["code"] for row in scalar_rows[:-1]]
    assert codes == [0, 1, 4, 6, 15]
    assert scalar_rows[-1]["unclipped_code"] == 18
    assert scalar_rows[-1]["code"] == 15
    packed = pack_unsigned_nibbles(codes, zero)
    unpacked = [q for byte in packed for q in (byte >> 4, byte & 15)][:len(codes)]
    assert packed.hex() == "0146f4"
    assert unpacked == codes
    tie_before = round(Fraction(1, 2)) + 3
    tie_inside = round(Fraction(1, 2) + 3)
    assert (tie_before, tie_inside) == (3, 4)
    assert round(Fraction(7, 2)) == 4 and round(Fraction(-7, 2)) == -4

    return {
        "schema_version": 1,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(),
        "implementation_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "fixture_sha256": hashlib.sha256(fixture_path.read_bytes()).hexdigest(),
        "scope": "Exact rational teaching arithmetic; no trained model, kernel benchmark or task-quality evaluation",
        "arithmetic": "Fraction; exact strings authoritative; decimal_display for readability only",
        "matrix_contract": contract,
        "weights": matrix_record(weights),
        "baseline": [{"name": name, "input": vector_record(x), "output": vector_record(y)}
                     for (name, x), y in zip(inputs, baseline)],
        "paths": paths,
        "scalar_affine": {
            "scale": value_record(scale), "zero_point": zero, "qmin": qmin, "qmax": qmax,
            "rows": scalar_rows, "packed_hex": packed.hex(), "true_count": len(codes),
            "unpacked_valid_codes": unpacked,
            "odd_zero_point_tie": {"round_then_add": tie_before, "round_after_add": tie_inside},
        },
        "execution_counts": {
            "weight_matrices": 1, "input_vectors": 2, "quantized_paths": 2,
            "matrix_elements_quantized_total": 16,
            "matvecs_including_baseline": 6, "scalar_affine_values": 6,
            "packing_roundtrips": 1, "model_forwards": 0, "optimizer_steps": 0,
            "timing_benchmarks": 0,
        },
        "checks": "All explicit hand-derived matrix/scalar expectations, half-step bounds, tie examples and nibble roundtrip passed",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Fresh report path; never overwritten")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"Refusing to overwrite {args.output}")
    fixture_path = Path(__file__).with_name("fixture.json")
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    report = build_report(fixture, fixture_path)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")
    print(json.dumps({
        "report": str(args.output), "execution_counts": report["execution_counts"],
        "weight_mse": {path["name"]: path["weight_mse"]["exact"] for path in report["paths"]},
        "checks": report["checks"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
