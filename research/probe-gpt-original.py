"""Metadata arithmetic and the read, fixed GPT-2 tokenizer; no weights/TF execution."""
from pathlib import Path
import hashlib
import importlib.util
import json
import math
import platform

root = Path(__file__).resolve().parents[1]
gpt1 = root / ".references/openai/finetune-transformer-lm"
gpt2 = root / ".references/openai/gpt-2"
shapes = json.loads((gpt1 / "model/params_shapes.json").read_text())
vocab1 = json.loads((gpt1 / "model/encoder_bpe_40000.json").read_text())
merges1 = (gpt1 / "model/vocab_40000.bpe").read_text(encoding="utf-8").splitlines()[1:]
gpt1_total = sum(math.prod(s) for s in shapes)
gpt1_formula = (len(vocab1) + 512) * 768 + 12 * (12 * 768**2 + 13 * 768)
assert gpt1_formula == gpt1_total
assert len(shapes) == 146

configs = []
for name in ["124M", "355M", "774M", "1558M"]:
    c = json.loads((gpt2 / "models" / name / "hparams.json").read_text())
    d, layers = c["n_embd"], c["n_layer"]
    # Derive the independent tensors from the fixed model.py, including affine LN/bias.
    tensors = {"input_output_shared": [c["n_vocab"], d], "positions": [c["n_ctx"], d],
               "final_norm_gain": [d], "final_norm_bias": [d]}
    per_layer = {"qkv_weight": [d, 3*d], "qkv_bias": [3*d],
                 "output_weight": [d, d], "output_bias": [d],
                 "ffn_up_weight": [d, 4*d], "ffn_up_bias": [4*d],
                 "ffn_down_weight": [4*d, d], "ffn_down_bias": [d],
                 "ln1_gain": [d], "ln1_bias": [d], "ln2_gain": [d], "ln2_bias": [d]}
    total = sum(math.prod(s) for s in tensors.values()) + layers * sum(math.prod(s) for s in per_layer.values())
    assert total == (c["n_vocab"] + c["n_ctx"]) * d + layers * (12*d*d + 13*d) + 2*d
    configs.append({"release_name": name, "config": c, "parameters": total,
                    "resident_weight_gib_if_bf16_only": total*2/2**30,
                    "bf16_full_context_kv_batch1_gib": 2*layers*c["n_ctx"]*d*2/2**30})

encoder_source = gpt2 / "src/encoder.py"
spec = importlib.util.spec_from_file_location("official_gpt2_encoder", encoder_source)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
encoder = module.get_encoder("124M", str(gpt2 / "models"))
texts = ["Hello", " Hello", "HELLO", "你好，世界！", "列表 list = [1, 2]", "a\n\nb", "<|endoftext|>"]
tokenized = []
for text in texts:
    ids = encoder.encode(text)
    recovered = encoder.decode(ids)
    assert recovered == text
    tokenized.append({"text": text, "utf8_bytes": len(text.encode("utf-8")), "ids": ids, "count": len(ids), "roundtrip": recovered})
assert len(module.bytes_to_unicode()) == len(set(module.bytes_to_unicode().values())) == 256

# Literal arithmetic of source top_p_logits threshold; not execution of old TensorFlow.
# With distinct probabilities the legacy rule excludes the threshold-crossing item.
probabilities = [.5, .3, .15, .05]
p = .9
prefix = []
running = 0
for probability in probabilities:
    running += probability
    prefix.append(running)
legacy_index = max(sum(value <= p for value in prefix)-1, 0)
standard_index = next(i for i, value in enumerate(prefix) if value >= p)

report = {"python": platform.python_version(), "scope": "Metadata calculation and official tokenizer only; not TF inference or training",
          "gpt1": {"vocabulary": len(vocab1), "merge_lines": len(merges1), "shape_tensors": len(shapes),
                   "pretrained_parameters": gpt1_total, "formula_parameters": gpt1_formula,
                   "vocabulary_entry_zero": next(k for k,v in vocab1.items() if v == 0)},
          "gpt2": configs, "gpt2_tokenizer": {"source_sha256": hashlib.sha256(encoder_source.read_bytes()).hexdigest(),
                   "vocabulary": len(encoder.encoder), "merges": len(encoder.bpe_ranks),
                   "endoftext_id": encoder.encoder["<|endoftext|>"], "cases": tokenized},
          "top_p_static_counterexample": {"probabilities": probabilities, "p": p,
                   "legacy_retained_count": legacy_index+1, "legacy_retained_mass": prefix[legacy_index],
                   "minimal_crossing_prefix_count": standard_index+1, "minimal_crossing_prefix_mass": prefix[standard_index],
                   "execution_scope": "Independent scalar translation of inspected index arithmetic; no TensorFlow run"}}
destination = root / "research/reading/gpt-original-probe.json"
destination.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
