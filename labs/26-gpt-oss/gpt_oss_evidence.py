"""Original, standard-library CPU examples for selected gpt-oss mechanisms.

No weights, model generation, network requests or API calls. The FP4 encoder uses
an explicitly chosen educational scale/rounding rule, not the training quantizer.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BLOCK_SIZE = 32
MAGNITUDES = (0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0)


def integer(value, name, minimum=1):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return value


def numbers(values, name):
    if not isinstance(values, (list, tuple)) or not values:
        raise ValueError(f"{name} must be a nonempty list/tuple")
    result = []
    for value in values:
        if type(value) not in (int, float):
            raise ValueError(f"{name} accepts only finite int/float values, not bool")
        try:
            number = float(value)
        except OverflowError as error:
            raise ValueError(f"{name} value too large for this demonstration") from error
        if not math.isfinite(number):
            raise ValueError(f"{name} contains a nonfinite number")
        result.append(number)
    return result


def choose_exponent(values):
    """Smallest supported power-of-two scale that avoids overflow at FP4 value 6."""
    largest = max(abs(x) for x in values)
    if largest == 0:
        return 0  # A documented canonical scale for the all-zero block.
    if largest > math.ldexp(6.0, 127):
        raise ValueError("values exceed the finite E8M0 scale range in this encoder")
    _, power = math.frexp(largest)
    exponent = max(-127, power - 3)
    while largest > math.ldexp(6.0, exponent):
        exponent += 1
    while exponent > -127 and largest <= math.ldexp(6.0, exponent - 1):
        exponent -= 1
    return exponent


def encode_block(values):
    values = numbers(values, "block")
    if len(values) != BLOCK_SIZE:
        raise ValueError("encode_block requires exactly 32 values")
    exponent = choose_exponent(values)
    scale = math.ldexp(1.0, exponent)
    codes = []
    for value in values:
        scaled = abs(value) / scale
        # A tie goes to the smaller magnitude. Zero is canonically positive.
        code = min(range(8), key=lambda i: (abs(scaled - MAGNITUDES[i]), MAGNITUDES[i]))
        if value < 0 and code != 0:
            code += 8
        codes.append(code)
    packed = [codes[i] | (codes[i + 1] << 4) for i in range(0, BLOCK_SIZE, 2)]
    return {"packed": packed, "scale_byte": exponent + 127}


def decode_block(block):
    if not isinstance(block, dict) or set(block) != {"packed", "scale_byte"}:
        raise ValueError("a block needs exactly packed and scale_byte")
    packed, scale_byte = block["packed"], block["scale_byte"]
    if not isinstance(packed, list) or len(packed) != 16:
        raise ValueError("packed must contain 16 bytes")
    integer(scale_byte, "scale_byte", 0)
    if scale_byte > 254:
        raise ValueError("scale byte 255 is outside this finite-value demonstration")
    decoded = []
    for byte in packed:
        integer(byte, "packed byte", 0)
        if byte > 255:
            raise ValueError("packed byte must be <= 255")
        for code in (byte & 15, byte >> 4):
            magnitude = MAGNITUDES[code & 7]
            value = -magnitude if code & 8 else magnitude
            decoded.append(math.ldexp(value, scale_byte - 127))
    return decoded


def quantize_rows(matrix):
    if not isinstance(matrix, list) or not matrix:
        raise ValueError("matrix must be a nonempty list of rows")
    rows = [numbers(row, "row") for row in matrix]
    width = len(rows[0])
    if any(len(row) != width for row in rows):
        raise ValueError("all rows must have the same width")
    encoded, decoded = [], []
    blocks_per_row = (width + BLOCK_SIZE - 1) // BLOCK_SIZE
    for row in rows:
        padded = row + [0.0] * (blocks_per_row * BLOCK_SIZE - width)
        blocks = [encode_block(padded[i:i + BLOCK_SIZE]) for i in range(0, len(padded), BLOCK_SIZE)]
        restored = [x for block in blocks for x in decode_block(block)][:width]
        encoded.append(blocks)
        decoded.append(restored)
    errors = [estimate - target for row, output in zip(rows, decoded) for target, estimate in zip(row, output)]
    count = len(rows) * width
    n_blocks = len(rows) * blocks_per_row
    return {"input": rows, "shape": [len(rows), width], "blocks": encoded, "decoded": decoded,
            "logical_values": count, "stored_slots": n_blocks * BLOCK_SIZE,
            "padding_values": n_blocks * BLOCK_SIZE - count, "blocks_per_row": blocks_per_row,
            "payload_bytes": n_blocks * 17, "effective_payload_bits_per_logical_value": n_blocks * 136 / count,
            "mse": math.fsum(x*x for x in errors) / count,
            "max_abs_error": max(abs(x) for x in errors)}


def sink_attention(scores, values, sink_logit):
    scores, values = numbers(scores, "scores"), numbers(values, "values")
    sink_logit = numbers([sink_logit], "sink_logit")[0]
    if len(scores) != len(values):
        raise ValueError("scores and scalar values must have matching lengths")
    offset = max(*scores, sink_logit)
    raw = [math.exp(x - offset) for x in scores]
    raw_sink = math.exp(sink_logit - offset)
    denominator = math.fsum(raw) + raw_sink
    weights = [x / denominator for x in raw]
    return {"weights": weights, "sink_weight": raw_sink / denominator,
            "real_weight_sum": math.fsum(weights),
            "output": math.fsum(weight * value for weight, value in zip(weights, values))}


def visible_positions(position, window=None):
    integer(position, "position", 0)
    if window is not None:
        integer(window, "window")
    first = 0 if window is None else max(0, position - window + 1)
    return list(range(first, position + 1))


def parameter_ledger(config):
    required = {"layers", "experts", "selected", "width", "expert_width", "vocab_rows",
                "query_heads", "kv_heads", "head_width", "window"}
    if not isinstance(config, dict) or set(config) != required:
        raise ValueError("configuration fields do not match this architecture")
    for key, value in config.items():
        integer(value, key)
    c = config
    L, E, k, d, I, V = (c[x] for x in ("layers", "experts", "selected", "width", "expert_width", "vocab_rows"))
    q, kv, h = (c[x] for x in ("query_heads", "kv_heads", "head_width"))
    if k > E or q % kv:
        raise ValueError("selected experts or query/KV head grouping is invalid")
    qkv_width = (q + 2*kv)*h
    attention = d*qkv_width + qkv_width + q*h*d + d + q + d
    expert_matrices = 3*d*I
    expert_biases = 2*I + d
    router_and_norm = d*E + E + d
    expert = expert_matrices + expert_biases
    total = 2*V*d + L*(attention + E*expert + router_and_norm) + d
    active = V*d + L*(attention + k*expert + router_and_norm) + d
    # Quantization groups follow each row's final axis, not one giant flat model vector.
    first_matrix_rows, first_row_width = L*E*2*I, d
    second_matrix_rows, second_row_width = L*E*d, I
    matrix_blocks = (first_matrix_rows * ((first_row_width+31)//32)
                     + second_matrix_rows * ((second_row_width+31)//32))
    quantized_matrix_values = L*E*expert_matrices
    payload = 17*matrix_blocks + 2*(total-quantized_matrix_values)
    return {"total": total, "paper_active_excluding_input_embedding": active,
            "embedding_each": V*d, "attention_per_layer": attention,
            "single_expert_matrices": expert_matrices, "single_expert_biases": expert_biases,
            "router_and_norm_per_layer": router_and_norm, "expert_matrix_total": quantized_matrix_values,
            "matrix_blocks": matrix_blocks, "matrix_padding_values": matrix_blocks*32-quantized_matrix_values,
            "conditional_mxfp4_payload_bytes": payload, "conditional_mxfp4_payload_gib": payload/2**30,
            "conditional_bf16_weight_gib": 2*total/2**30}


def cache_ledger(config, tokens, batch=1, element_bytes=2):
    parameter_ledger(config)  # Same explicit architecture contract.
    integer(tokens, "tokens"); integer(batch, "batch"); integer(element_bytes, "element_bytes")
    L = config["layers"]
    local_layers, full_layers = (L+1)//2, L//2
    bytes_per_layer_position = 2*batch*config["kv_heads"]*config["head_width"]*element_bytes
    full = L*tokens*bytes_per_layer_position
    optimized = (full_layers*tokens + local_layers*min(tokens, config["window"]))*bytes_per_layer_position
    return {"tokens": tokens, "batch": batch, "element_bytes": element_bytes,
            "full_layers": full_layers, "local_layers": local_layers,
            "reference_full_allocation_bytes": full, "reference_full_allocation_gib": full/2**30,
            "hypothetical_rolling_bytes": optimized, "hypothetical_rolling_gib": optimized/2**30}


def build_report(tokens=131072, batch=1, element_bytes=2):
    source_path = HERE / "model-facts.json"
    facts = json.loads(source_path.read_text(encoding="utf-8"))
    models = [{"name": row["name"], "source": row["source"], "config": row["config"],
               "parameters": parameter_ledger(row["config"]),
               "cache": cache_ledger(row["config"], tokens, batch, element_bytes)} for row in facts["models"]]
    small = [0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8]*4
    outlier = small[:-1] + [24.0]
    quantization = {
        "exact_grid": quantize_rows([[-6,-4,-3,-2,-1.5,-1,-.5,0,.5,1,1.5,2,3,4,6]]),
        "small": quantize_rows([small]),
        "one_outlier": quantize_rows([outlier]),
        "two_rows_33": quantize_rows([[1.0]*33, [2.0]*33]),
    }
    for name in ("small", "one_outlier"):
        row = quantization[name]
        row["unchanged_first_31_mse"] = math.fsum((x-y)**2 for x,y in zip(small[:31],row["decoded"][0][:31]))/31
    sink_cases = [{"visible_count": n, **sink_attention([0.0]*n,[1.0]*n,0.0)} for n in (1,2,3)]
    return {"metadata": {"python": sys.version.split()[0], "program_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                         "model_facts_sha256": hashlib.sha256(source_path.read_bytes()).hexdigest(),
                         "scope": "original standard-library CPU arithmetic; no model weights, API, network or GPU",
                         "encoder_rule": "minimum non-overflow power-of-two scale; nearest magnitude; ties to smaller magnitude; not upstream training quantizer",
                         "memory_scope": "raw quantized matrix bytes and assumed BF16 other parameters; no runtime/header/activation overhead"},
            "models": models, "quantization": quantization, "sink_cases": sink_cases,
            "sink_extreme": sink_attention([-1000.0,1000.0],[2.0,4.0],1000.0),
            "window_positions": {str(p):visible_positions(p,128) for p in (0,127,128)}}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    parser.add_argument("--tokens", type=int, default=131072)
    parser.add_argument("--batch", type=int, default=1)
    parser.add_argument("--kv-bytes", type=int, default=2)
    args = parser.parse_args()
    if args.output is not None and args.output.exists():
        parser.error("output directory already exists; choose a new directory")
    try:
        report = build_report(args.tokens,args.batch,args.kv_bytes)
    except ValueError as error:
        parser.error(str(error))
    if args.output is not None:
        args.output.mkdir(parents=True,exist_ok=False)
        with (args.output/"report.json").open("x",encoding="utf-8") as file:
            json.dump(report,file,ensure_ascii=False,indent=2);file.write("\n")
    summary = {"models":len(report["models"]),
               "total_parameters":[r["parameters"]["total"] for r in report["models"]],
               "row_padding_bytes":report["quantization"]["two_rows_33"]["payload_bytes"],
               "small_mse":report["quantization"]["small"]["unchanged_first_31_mse"],
               "outlier_mse":report["quantization"]["one_outlier"]["unchanged_first_31_mse"],
               "sink_extreme":report["sink_extreme"],"saved_to":str(args.output) if args.output else None}
    print(json.dumps(summary,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
