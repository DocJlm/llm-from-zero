"""Check design arithmetic only; this is not the planned Lab53 implementation."""
import hashlib
import json
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "research/reading/adaptation-design-fixture.json"
data = json.loads(PATH.read_text(encoding="utf-8"))

def exact(value):
    return F(str(value))

def dot(a, b):
    return sum((exact(x) * exact(y) for x, y in zip(a, b, strict=True)), F(0))

assert len(data["X"]) == 2 and all(len(group) == 3 for group in data["X"])
assert all(len(row) == 4 for group in data["X"] for row in group)
assert sum(sum(row) for row in data["valid"]) == 5
assert all((label != -100) == valid for ls, vs in zip(data["labels"], data["valid"], strict=True)
           for label, valid in zip(ls, vs, strict=True))
x = data["X"][0][0]
pre = [dot(row, x) + exact(b) for row, b in zip(data["W1"], data["b1"], strict=True)]
h = [max(F(0), value) for value in pre]
logits = [dot(row, h) + exact(b) for row, b in zip(data["W2"], data["b2"], strict=True)]
assert pre == [F(7, 8), F(-1, 8), F(3, 8), F(1, 8)]
assert logits == [F(1, 2), F(-1, 8), F(3, 32)]
base = 4 * 4 + 4 + 3 * 4 + 3
adapter = 1 * (4 + 4) + 2 * (4 + 3)
assert (base, adapter, 24 + base + adapter, 24 + adapter) == (35, 22, 81, 46)
scales = [F(x) for x in data["double_quantization"]["hand_case"]["scales"]]
offset = sum(scales) / len(scales)
centered = [s - offset for s in scales]
norm = [s / max(map(abs, centered)) for s in centered]
assert offset == F(15, 4) and norm == [F(-11, 17), F(-7, 17), F(1, 17), F(1)]
assert 257 * 64 + 1 == data["double_quantization"]["real_block_case"]["count"]
nf4 = data["nf4"]["codes"]
assert len(nf4) == 16 and all(a < b for a, b in zip(nf4, nf4[1:])) and nf4[7] == 0

# Enumerate actual matrix sizes in the proposed arithmetic-only scenario.
cfg = data["budget_model"]
L, d, f, v, rank = (cfg[k] for k in ["layers", "d_model", "d_ff", "vocab", "rank"])
shapes = ([(d, d)] * 4 + [(f, d), (f, d), (d, f)]) * L
sizes = [out * inp for out, inp in shapes]
first = [(n + 63) // 64 for n in sizes]
second = [(n + 255) // 256 for n in first]
Nq = sum(sizes)
Nfloat = 2 * v * d + cfg["rms_norm_vectors"] * d
Na = sum(rank * (out + inp) for out, inp in shapes)
packed = sum((n + 1) // 2 for n in sizes)
dq_metadata = sum(first) + 4 * sum(second) + 4 * len(shapes)
quantized = packed + dq_metadata
without_dq = packed + 4 * sum(first)
float_base = 2 * Nfloat
adapter_weight = adapter_gradient = 2 * Na
adam_states = 8 * Na
static = quantized + float_base + adapter_weight + adapter_gradient + adam_states
assert (Nq, Nfloat, Na) == (3407872, 526592, 163840)
assert (len(shapes), sum(first), sum(second)) == (28, 53248, 208)
assert (packed, dq_metadata, quantized, without_dq) == (1703936, 54192, 1758128, 1916928)
assert (float_base, adapter_weight, adapter_gradient, adam_states, static) == (1053184, 327680, 327680, 1310720, 4777392)
assert max(sizes) * 2 == 393216
assert cfg["microbatch"] * cfg["context"] * cfg["vocab"] * 2 == 524288
assert cfg["valid_targets_per_microbatch"] * cfg["accumulation"] == 1024

print(json.dumps({
    "status": "design_arithmetic_checked_only_no_lab_implementation_or_run",
    "fixture_sha256": hashlib.sha256(PATH.read_bytes()).hexdigest(),
    "first_zero_B_row": {"preactivation": [str(z) for z in pre], "logits": [str(z) for z in logits]},
    "coordinates": {"base_parameters": base, "adapter_parameters": adapter, "full_diagnostic": 81, "quantized_diagnostic": 46},
    "hand_scale": {"offset": str(offset), "normalized": [str(z) for z in norm]},
    "budget": {"quantized_base_parameters": Nq, "floating_base_parameters": Nfloat, "adapters": Na,
               "matrices": len(shapes), "first_scale_count": sum(first), "second_scale_count": sum(second),
               "packed_bytes": packed, "dq_metadata_bytes": dq_metadata, "quantized_base_bytes": quantized,
               "base_without_dq_bytes": without_dq, "floating_base_bytes": float_base,
               "adapter_weight_bytes": adapter_weight, "adapter_gradient_bytes": adapter_gradient,
               "adam_states_bytes": adam_states, "static_core_bytes": static, "shared_codebook_bytes": 1088},
    "not_checked": ["full gradients", "actual quantization errors", "dropout masks", "ReLU margin for all branches",
                    "merge counterexamples", "runtime", "GPU memory", "training quality"],
}, ensure_ascii=False, indent=2))
