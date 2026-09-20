"""Independent root comparison against inspected upstream CPU implementations."""
from pathlib import Path
import hashlib
import importlib.util
import json
import math
import random
import sys
import torch

root = Path(__file__).resolve().parents[1]
upstream = root / ".references/openai/gpt-oss"
sys.path.insert(0, str(upstream))
from gpt_oss.torch.weights import Checkpoint
from gpt_oss.torch.model import sdpa
lab_path = root / "labs/26-gpt-oss/gpt_oss_evidence.py"
spec = importlib.util.spec_from_file_location("lab26", lab_path)
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

# Exhaust all 256 packed bytes (both nibbles), using 3 exactly representable scales.
decode_cases = 0
for exponent in [-7, 0, 7]:
    packed_rows = [[value]*16 for value in range(256)]
    arrays = {"blocks": torch.tensor(packed_rows, dtype=torch.uint8).reshape(1, 256, 16),
              "scales": torch.full((1, 256), exponent+127, dtype=torch.uint8)}
    checkpoint = object.__new__(Checkpoint)
    checkpoint.tensor_name_to_file = {key: "synthetic; no checkpoint file" for key in arrays}
    checkpoint._get_tensor = lambda name: arrays[name]
    actual = checkpoint._get_mxfp4_tensor("blocks", "scales", dtype=torch.float64).reshape(256, 32)
    for value, row in enumerate(actual.tolist()):
        decoded = lab.decode_block({"packed": [value]*16, "scale_byte": exponent+127})
        assert decoded == row
        assert [math.copysign(1., v) for v in decoded] == [math.copysign(1., v) for v in row]
        decode_cases += 1

# One scalar Q=1 allows independently chosen key scores and scalar values.
# Compare last causal query, including optional local-window pruning.
rng = random.Random(20260919)
sink_cases = []
for length in [1, 3, 7]:
    scores = [rng.uniform(-5, 5) for _ in range(length)]
    values = [rng.uniform(-3, 3) for _ in range(length)]
    for sink in [-5., 0., 5.]:
        for window in [0, 2]:
            q = torch.ones(length, 1, 1, 1, dtype=torch.float64)
            k = torch.tensor(scores, dtype=torch.float64).reshape(length, 1, 1)
            v = torch.tensor(values, dtype=torch.float64).reshape(length, 1, 1)
            expected = sdpa(q, k, v, torch.tensor([sink], dtype=torch.float64), 1., window)[-1, 0].item()
            selected = list(range(length)) if window == 0 else list(range(max(0, length-window), length))
            actual = lab.sink_attention([scores[i] for i in selected], [values[i] for i in selected], sink)["output"]
            assert abs(actual-expected) < 1e-12
            sink_cases.append({"length": length, "window": window, "sink": sink, "absolute_error": abs(actual-expected)})

result = {"torch": torch.__version__, "device": "cpu", "dtype": "float64", "seed": 20260919,
          "lab_sha256": hashlib.sha256(lab_path.read_bytes()).hexdigest(),
          "decode_blocks": decode_cases, "decoded_values": decode_cases*32,
          "decoder_scope": "All 256 packed byte values at exponents -7, 0, 7, including negative zero signs; original unpacker with synthetic arrays",
          "sink_cases": sink_cases,
          "scope": "Tiny original unpacker/sdpa calls only; no checkpoint loading, quantizer training or GPU"}
(root/"research/reading/gpt-oss-root-validation.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
print(json.dumps({"decoded_blocks": decode_cases, "decoded_values": decode_cases*32,
                  "sink_cases": len(sink_cases), "max_sink_error": max(row["absolute_error"] for row in sink_cases)}))
