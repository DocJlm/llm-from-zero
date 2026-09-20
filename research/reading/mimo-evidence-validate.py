"""Independently check saved arithmetic and the published parameter-key index."""
import hashlib
import itertools
import json
import math
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs/18-mimo-evidence"
report = json.loads((Path(__file__).with_name("mimo-evidence-run-20260919") / "report.json").read_text(encoding="utf-8"))
manifest = json.loads((ROOT / "research/manifests/huggingface--mimo-7b.json").read_text(encoding="utf-8"))
assert hashlib.sha256((LAB / "mimo_evidence.py").read_bytes()).hexdigest() == report["source_sha256"]
assert hashlib.sha256((LAB / "architecture.json").read_bytes()).hexdigest() == report["architecture_sha256"]

# Literal tensor shapes independently traced from fixed MiMo/Qwen2 constructors.
# Do not import the lab counter or execute upstream remote source.
layer_shapes = {
    "self_attn.q_proj.weight": (4096, 4096), "self_attn.q_proj.bias": (4096,),
    "self_attn.k_proj.weight": (1024, 4096), "self_attn.k_proj.bias": (1024,),
    "self_attn.v_proj.weight": (1024, 4096), "self_attn.v_proj.bias": (1024,),
    "self_attn.o_proj.weight": (4096, 4096),
    "mlp.gate_proj.weight": (11008, 4096), "mlp.up_proj.weight": (11008, 4096),
    "mlp.down_proj.weight": (4096, 11008),
    "input_layernorm.weight": (4096,), "post_attention_layernorm.weight": (4096,),
}
shapes = {f"model.layers.{layer}.{name}": shape for layer in range(36) for name, shape in layer_shapes.items()}
shapes.update({"model.embed_tokens.weight": (151680, 4096), "lm_head.weight": (151680, 4096),
               "model.norm.weight": (4096,)})
main_count = sum(math.prod(shape) for shape in shapes.values())
mtp_shapes = layer_shapes | {"input_proj.weight": (4096, 8192), "token_layernorm.weight": (4096,),
                            "hidden_layernorm.weight": (4096,), "final_layernorm.weight": (4096,)}
shapes.update({f"model.mtp_layers.0.{name}": shape for name, shape in mtp_shapes.items()})
full_count = sum(math.prod(shape) for shape in shapes.values())
assert main_count == report["resource_estimates"]["parameters"]["main"]
assert full_count == report["resource_estimates"]["parameters"]["with_mtp"]
model_audits = []
base_files = {x["path"]: x for x in manifest["models"][0]["files"]}
base_config = json.loads((ROOT / base_files["config.json"]["cache_path"]).read_text(encoding="utf-8"))
verified_files = 0
for model in manifest["models"]:
    files = {x["path"]: x for x in model["files"]}
    for file in files.values():
        data = (ROOT / file["cache_path"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == file["sha256"]
        verified_files += 1
    index = json.loads((ROOT / files["model.safetensors.index.json"]["cache_path"]).read_text(encoding="utf-8"))
    assert set(index["weight_map"]) == set(shapes), model["repository"]
    assert full_count * 2 == index["metadata"]["total_size"]
    config = json.loads((ROOT / files["config.json"]["cache_path"]).read_text(encoding="utf-8"))
    changes = {k: {"base": base_config.get(k), "current": config.get(k)}
               for k in sorted(set(base_config) | set(config)) if base_config.get(k) != config.get(k)}
    model_audits.append({"repository": model["repository"], "revision": model["commit"],
                         "parameter_keys_match": len(shapes), "config_changes_from_base": changes,
                         "source_identical_to_base": all(files[n]["sha256"] == base_files[n]["sha256"]
                                                         for n in ("modeling_mimo.py", "configuration_mimo.py"))})

for item in report["evaluation"]["per_question"]:
    for k in (1, 2, 4):
        candidates = list(itertools.combinations(item["correctness"], k))
        observed = Fraction(sum(any(c) for c in candidates), len(candidates))
        assert str(observed) == item["metrics"][f"pass@{k}"]["exact"]
for k in (1, 2, 4):
    mean = sum((Fraction(item["metrics"][f"pass@{k}"]["exact"]) for item in report["evaluation"]["per_question"]), Fraction(0)) / 4
    assert str(mean) == report["evaluation"]["macro_average"][f"pass@{k}"]["exact"]
for item in report["rewards"]["examples"].values():
    values = [v for group in item["passed"] for v in group]
    soft = sum((score * passed for score, passed in zip([Fraction(1, 10)] * 2 + [Fraction(3, 20)] * 2 + [Fraction(1, 4)] * 2, values)), Fraction(0))
    strict = Fraction(1, 5) * all(values[:2]) + Fraction(3, 10) * all(values[:4]) + Fraction(1, 2) * all(values)
    assert str(soft) == item["soft"]["exact"] and str(strict) == item["strict"]["exact"]
for depth, rows in report["parallel_mtp_index_only"].items():
    depth = int(depth)
    assert len(rows) == 6 - depth
    for position, row in enumerate(rows):
        assert row == {"main_position": position, "main_input_token": 101 + position,
                       "teacher_position": position + depth, "teacher_token": 101 + position + depth,
                       "target_position": position + depth + 1, "target_token": 102 + position + depth}
for row in report["resource_estimates"]["main_kv"]:
    # One layer, one time position has K and V, each a (8,128) FP16/BF16 array.
    one_position = 8 * 128 * 2 * 2
    actual = sum(one_position * row["tokens"] for _ in range(36))
    assert actual == row["main_kv_bytes"]
    assert actual / 2**30 == row["main_kv_gib"]
    assert (full_count * 2 + actual) / 2**30 == row["weight_plus_main_kv_gib_lower_bound"]

result = {"status": "passed", "source_sha256": report["source_sha256"],
          "verified_upstream_small_file_sha256": verified_files,
          "tensor_shape_keys": len(shapes), "main_parameters": main_count, "total_parameters": full_count,
          "assumed_bytes_per_weight": 2, "index_bytes": full_count * 2,
          "report_checks": ["four questions at k=1/2/4 by subset enumeration", "four strict/soft rewards",
                            "twelve MTP position records", "four KV budgets"],
          "upstream_weight_data_downloaded": False, "models": model_audits,
          "source_scope": "Qwen2 v4.51.1 six constructors only; MiMo custom wrapper full; weight index keys/metadata only",
          "qwen_source_sha256": "1760c628019995d3564c8572be6c5149f488b6c3aa95ceda16099c2516e146ff"}
out = Path(__file__).with_name("mimo-evidence-validation.json")
out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: v for k, v in result.items() if k != "models"}, ensure_ascii=False, indent=2))
