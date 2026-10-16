"""Authored RVQ/rate examples and pinned, unmodified EnCodec integer packing.

No neural codec, learned codebooks, weights, audio or entropy coder is executed.
See CODEC_SPEC_V1.md. Upstream binary.py is loaded directly, not package __init__.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
import json
import math
from pathlib import Path
import platform
import struct
import sys

import numpy as np

from fetch_codec_binary import REVISION, checked_sources

AUTHORED = {
    "kind": "author_supplied_numbers_not_model_outputs",
    "target": [3.4, 1.6],
    "codebooks": [
        [[0, 0], [3, 2], [-3, 0], [0, -3]],
        [[0, 0], [.5, 0], [.5, -.5], [0, -.5]],
        [[0, 0], [-.1, .1], [.1, .1], [.1, -.1]],
    ],
    "code_matrix_K_T": [[0, 1023, 1, 511], [1023, 0, 512, 2]],
    "entropy_symbols": [0, 0, 0, 0, 1, 1, 2, 3],
    "entropy_p": [.5, .25, .125, .125],
    "entropy_q": [.25, .25, .25, .25],
    "scale_values": [.5, 1., 2.],
}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def close(actual, expected):
    require(np.allclose(actual, expected, rtol=0, atol=1e-12), f"{actual} != {expected}")


def nearest(residual, book):
    distances = np.sum((book - residual) ** 2, axis=-1)
    index = int(np.argmin(distances))
    return index, book[index], distances


def validated_values(values, bits):
    for value in values:
        if type(value) is not int or not 0 <= value < 2 ** bits:
            raise ValueError("Expected an integer in the declared unsigned range")
    return values


def pack(binary, values, bits=10):
    validated_values(values, bits)
    stream = io.BytesIO()
    packer = binary.BitPacker(bits, stream)
    for value in values:
        packer.push(value)
    packer.flush()
    return stream.getvalue()


def unpack_count(binary, data, count, bits=10):
    unpacker = binary.BitUnpacker(bits, io.BytesIO(data))
    values = []
    for _ in range(count):
        value = unpacker.pull()
        if value is None:
            raise EOFError("Fewer symbols than declared")
        values.append(value)
    return values


def expected_error(fn, kind):
    try:
        fn()
    except kind as error:
        return {"type": type(error).__name__, "message": str(error)}
    raise AssertionError(f"Expected {kind.__name__}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    sources = checked_sources(args.source_root)
    # Identity checked before executing the source. Its torch test is not called.
    spec = importlib.util.spec_from_file_location(
        "lab104_pinned_encodec_binary", args.source_root / "encodec/binary.py")
    binary = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(binary)
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "authored-cases.json").write_text(
        json.dumps(AUTHORED, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    checks = []

    def record(case_id, fn):
        try:
            observed = fn()
            checks.append({"id": case_id, "expectation_met": True, "observed": observed})
        except Exception as error:
            checks.append({"id": case_id, "expectation_met": False,
                           "error": {"type": type(error).__name__, "message": str(error)}})

    def q01():
        target = np.array(AUTHORED["target"], dtype=float)
        residual = target.copy()
        reconstruction = np.zeros_like(target)
        steps = []
        for book in np.array(AUTHORED["codebooks"], dtype=float):
            index, value, distances = nearest(residual, book)
            residual -= value
            reconstruction += value
            steps.append({"index": index, "selected": value.tolist(),
                          "candidate_squared_distances": distances.tolist(),
                          "residual": residual.tolist(), "reconstruction": reconstruction.tolist(),
                          "squared_error": float(np.dot(residual, residual))})
        require([s["index"] for s in steps] == [1, 2, 1], "RVQ indices")
        close([s["squared_error"] for s in steps], [.32, .02, 0])
        close(reconstruction, target)
        return steps

    def q02():
        residual = np.array([1.2])
        _, first, _ = nearest(residual, np.array([[0.], [1.]]))
        residual -= first
        _, bad_second, _ = nearest(residual, np.array([[1.], [2.]]))
        _, zero_second, _ = nearest(residual, np.array([[0.], [1.], [2.]]))
        errors = [float(residual @ residual), float((residual-bad_second) @ (residual-bad_second)),
                  float((residual-zero_second) @ (residual-zero_second))]
        close(errors, [.04, .64, .04])
        return {"squared_errors_first_bad_second_zero_option": errors}

    def q03():
        matrix = {}
        for rate, books, wanted in [(24000, [2, 4, 8, 16, 32], [1.5, 3, 6, 12, 24]),
                                    (48000, [2, 4, 8, 16], [3, 6, 12, 24])]:
            rates = [(rate / 320) * n * math.log2(1024) / 1000 for n in books]
            close(rates, wanted)
            matrix[str(rate)] = {"positions_per_second": rate // 320, "codebooks": books, "kbps": rates}
        pcm = {"24k_mono_pcm16_bps": 24000 * 16, "48k_stereo_pcm16_bps": 48000 * 2 * 16}
        require(list(pcm.values()) == [384000, 1536000], "PCM units")
        return {"fixed_index_rates": matrix, "pcm": pcm, "codec_channel_factor_already_in_joint_model": True}

    def q04():
        codes = np.array(AUTHORED["code_matrix_K_T"])
        values = codes.T.reshape(-1).tolist()
        actual = pack(binary, values)
        integer_reference = sum(value * (2 ** (10 * i)) for i, value in enumerate(values))
        expected = integer_reference.to_bytes(10, "little")
        require(actual == expected, "Independent byte reference")
        restored = np.array(unpack_count(binary, actual, 8)).reshape(4, 2).T
        require(np.array_equal(restored, codes), "Round trip axes")
        wrong_values = codes.reshape(-1).tolist()
        wrong_restore = np.array(unpack_count(binary, pack(binary, wrong_values), 8)).reshape(4, 2).T
        require(not np.array_equal(wrong_restore, codes), "Wrong layout must be detectable")
        (args.out / "authored-eight-codes.bin").write_bytes(actual)
        return {"values_time_then_codebook": values, "hex": actual.hex(), "bytes": len(actual),
                "restored_K_T": restored.tolist(), "wrong_order_K_T": wrong_restore.tolist()}

    def q05():
        rows = []
        for length, expected in [(320, 1), (321, 2), (24000, 75), (24001, 76)]:
            # Each adopted strided conv pads to ceil(length/stride); stride-1 layers preserve length.
            stage_length = length
            stages = []
            for stride in [2, 4, 5, 8]:
                stage_length = (stage_length + stride - 1) // stride
                stages.append(stage_length)
            require(stage_length == expected == math.ceil(length / 320), "Geometry length")
            data = pack(binary, [i % 1024 for i in range(2 * expected)])
            require(len(data) == math.ceil(20 * expected / 8), "Final byte padding")
            rows.append({"sample_frames": length, "derived_stages": stages, "latent_frames": stage_length,
                         "payload_bytes": len(data), "model_executed": False})
        return rows

    def q06():
        metadata = {"m": "encodec_24khz", "al": 24000, "nc": 2, "lm": False}
        stream = io.BytesIO()
        binary.write_ecdc_header(stream, metadata)
        header = stream.getvalue()
        magic, version, size = struct.unpack("!4sBI", header[:9])
        require(magic == b"ECDC" and version == 0 and size == len(header[9:]), "Header layout")
        require(binary.read_ecdc_header(io.BytesIO(header)) == metadata, "Metadata round trip")
        payload = pack(binary, [i % 1024 for i in range(150)])
        require(len(payload) == 188, "One nominal second of authored codes")
        combined = header + payload
        (args.out / "authored-24k-container.bin").write_bytes(combined)
        return {"metadata": metadata, "fixed_header_bytes": 9, "json_bytes": size,
                "header_hex": header.hex(), "payload_bytes": len(payload), "total_bytes": len(combined),
                "container_bits_per_assumed_second": len(combined) * 8,
                "is_model_compressed_audio": False}

    def q07():
        metadata = {"m": "encodec_48khz", "al": 96000, "nc": 4, "lm": False}
        stream = io.BytesIO()
        binary.write_ecdc_header(stream, metadata)
        header_bytes = len(stream.getvalue())
        segments = []
        for i, offset in enumerate(range(0, 96000, 47520)):
            length = min(48000, 96000-offset)
            frames = math.ceil(length / 320)
            scale = AUTHORED["scale_values"][i]
            stream.write(struct.pack("!f", scale))
            payload = pack(binary, [(j + i) % 1024 for j in range(frames * 4)])
            stream.write(payload)
            segments.append({"offset": offset, "samples": length, "frames": frames,
                             "scale": scale, "scale_bytes": 4, "payload_bytes": len(payload)})
        require([s["frames"] for s in segments] == [150, 150, 3], "Overlap and tail geometry")
        require(sum(s["payload_bytes"] for s in segments) == 1515, "Overlap payload")
        data = stream.getvalue()
        require(len(data) == header_bytes + 1515 + 12, "Container overhead")
        (args.out / "authored-48k-segmented-container.bin").write_bytes(data)
        return {"segments": segments, "header_bytes": header_bytes, "total_bytes": len(data),
                "ideal_no_overlap_payload_bytes": 1500, "actual_container_bps_for_assumed_2s": len(data)*4,
                "geometry_and_authored_codes_only": True}

    def q08():
        sequence = np.array(AUTHORED["entropy_symbols"])
        p, q = np.array(AUTHORED["entropy_p"]), np.array(AUTHORED["entropy_q"])
        p_bits = float(-np.log2(p[sequence]).sum())
        q_bits = float(-np.log2(q[sequence]).sum())
        close([p_bits, q_bits], [14, 16])
        return {"ideal_bits_p": p_bits, "ideal_bits_q": q_bits,
                "ceil_byte_counts": [math.ceil(p_bits/8), math.ceil(q_bits/8)],
                "entropy_coder_or_LM_executed": False}

    def q09():
        gradients = np.array([[3., 0.], [-30., 0.]])
        norms = np.linalg.norm(gradients, axis=1)
        equal = gradients / norms[:, None] * .5
        weighted = gradients / norms[:, None] * np.array([.25, .75])[:, None]
        close(equal.sum(0), [0, 0])
        close(weighted.sum(0), [-.5, 0])
        lagged_norm = np.linalg.norm(np.array([6., 0.]) * .5 / 3)
        parameter_vectors = np.diag([10., 1.]).T @ np.array([[.5, 0.], [0., .5]]).T
        parameter_norms = np.linalg.norm(parameter_vectors, axis=0)
        close(lagged_norm, 1)
        close(parameter_norms, [5., .5])
        return {"equal_scaled": equal.tolist(), "equal_sum": equal.sum(0).tolist(),
                "unequal_scaled": weighted.tolist(), "unequal_sum": weighted.sum(0).tolist(),
                "lagged_history_instant_norm": float(lagged_norm),
                "parameter_norms_after_J_transpose": parameter_norms.tolist(),
                "epsilon_ignored_in_this_explicit_math_example": True}

    def q10():
        x, q1_value, q2_value = 3.4, 3., .5
        residual_value = x-q1_value
        dq1_dx = 1.
        dr_dx = 1.-dq1_dx
        dq2_dx = dr_dx
        later_commitment_grad = 2*(residual_value-q2_value)*dr_dx
        with_detach_dr_dx = 1.
        close([dr_dx, dq2_dx, dq1_dx+dq2_dx, later_commitment_grad,
               dq1_dx+with_detach_dr_dx], [0, 0, 1, 0, 2])
        return {"input": x, "quantized_values": [q1_value, q2_value],
                "residual_value": residual_value, "dr_dx": dr_dx, "dq2_dx": dq2_dx,
                "sum_derivative": dq1_dx+dq2_dx, "later_commitment_gradient_to_x": later_commitment_grad,
                "sum_derivative_after_only_detaching_residual_subtrahend": dq1_dx+with_detach_dr_dx,
                "autograd_or_upstream_training_executed": False}

    def q11():
        rejected = []
        for bad in [-1, 1024, True, 1.5, float("nan")]:
            rejected.append({"input_repr": repr(bad),
                             "error": expected_error(lambda: pack(binary, [bad]), ValueError)})
        valid = pack(binary, [0, 1023, 2])
        truncated = expected_error(lambda: unpack_count(binary, valid[:-1], 3), EOFError)
        tiny = pack(binary, [5], bits=3)
        ghost = unpack_count(binary, tiny, 2, bits=3)
        require(ghost == [5, 0], "Padding ghost")
        stream = io.BytesIO()
        binary.write_ecdc_header(stream, {"test": "authored"})
        header = stream.getvalue()
        bad_magic = expected_error(lambda: binary.read_ecdc_header(io.BytesIO(b"XXXX"+header[4:])), ValueError)
        bad_version = expected_error(lambda: binary.read_ecdc_header(io.BytesIO(header[:4]+b"\x01"+header[5:])), ValueError)
        return {"author_wrapper_rejections": rejected, "truncated": truncated,
                "three_bit_one_symbol_hex": tiny.hex(), "unbounded_interpretation": ghost,
                "bad_magic": bad_magic, "bad_version": bad_version}

    def q12():
        class ShortReader(io.BytesIO):
            def read(self, size=-1):
                return super().read(min(size, 3) if size >= 0 else 3)
        data = b"123456789"
        ordinary = binary._read_exactly(io.BytesIO(data), 9)
        short = binary._read_exactly(ShortReader(data), 9)
        require(ordinary == data, "Ordinary BytesIO")
        require(short == b"123456", "Expected diagnostic of pinned short-read bug")
        return {"requested_bytes": 9, "ordinary_returned_bytes": len(ordinary),
                "short_reader_max_chunk": 3, "short_returned_bytes": len(short),
                "short_hex": short.hex(), "upstream_short_read_correct": False,
                "scope": "diagnostic_hit_not_upstream_streaming_acceptance"}

    for i, fn in enumerate([q01, q02, q03, q04, q05, q06, q07, q08, q09, q10, q11, q12], 1):
        record(f"Q{i:02}", fn)
    artifacts = []
    for path in sorted(args.out.iterdir()):
        data = path.read_bytes()
        artifacts.append({"path": path.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    source_files = {}
    for name in ["codec_arithmetic.py", "fetch_codec_binary.py", "CODEC_SPEC_V1.md"]:
        data = Path(__file__).with_name(name).read_bytes()
        source_files[name] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    report = {
        "schema": "lab104-codec-arithmetic-v1", "created_at": datetime.now(timezone.utc).isoformat(),
        "environment": {"python": sys.version, "numpy": np.__version__, "platform": platform.platform()},
        "sources": {"revision": REVISION, "files": sources, "executed": "binary.py standard-library functions only"},
        "author_files": source_files, "checks": checks, "artifacts": artifacts,
        "all_expectations_met": all(c["expectation_met"] for c in checks),
        "limits": ["No model or learned codebook execution", "No audio, hearing, ASR, GPU or entropy coder",
                   "Geometry and derivative cases are authored arithmetic, not neural execution",
                   "Q12 confirms an upstream short-read defect; it is not a codec correctness pass"],
    }
    (args.out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+"\n", "utf-8")
    print(json.dumps({"checks": len(checks), "all_expectations_met": report["all_expectations_met"],
                      "known_upstream_limit": "Q12 short read", "out": str(args.out)}, ensure_ascii=False))
    return 0 if report["all_expectations_met"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
