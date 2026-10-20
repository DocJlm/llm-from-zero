"""Metadata-only architecture count and explicit resource arithmetic; no weights or forward."""
import argparse
from collections import defaultdict
import importlib.metadata
from pathlib import Path
import time

from common_v1 import LAB, ROOT, canonical, checked_imports, identity, new_output, read, require, write


def derive(model_dir, output):
    model_dir = Path(model_dir).resolve()
    output = new_output(output)
    (output / "derive_resource_design_v1.py").write_bytes(Path(__file__).read_bytes())
    checked_imports()
    from qwen_adapter_v2 import LOCK
    config_raw = read(model_dir / "config.json")
    index = read(model_dir / "model.safetensors.index.json")
    for entry in LOCK["metadata"]:
        path = model_dir / entry["name"]
        require(path.stat().st_size == entry["bytes"] and identity(path)["sha256"] == entry["sha256"], "metadata identity")
    started = time.perf_counter()
    import torch
    import transformers
    from transformers import Qwen2VLConfig, Qwen2VLForConditionalGeneration
    require(torch.__version__ == "2.9.1+cpu" and transformers.__version__ == "4.57.3", "analysis environment changed")
    config = Qwen2VLConfig.from_dict(config_raw)
    config._attn_implementation = "eager"
    with torch.device("meta"):
        model = Qwen2VLForConditionalGeneration(config)
    require(all(p.is_meta for p in model.parameters()) and all(b.is_meta for b in model.buffers()), "real tensor allocated in model")
    seen, aliases, parameters = {}, [], []
    for name, p in model.named_parameters(remove_duplicate=False):
        if id(p) in seen:
            aliases.append({"name":name, "same_as":seen[id(p)]})
        else:
            seen[id(p)] = name
            parameters.append(dict(name=name, shape=list(p.shape), numel=p.numel(), meta=True))
    count = sum(p["numel"] for p in parameters)
    groups = defaultdict(int)
    for p in parameters:
        groups["vision" if ".visual." in p["name"] else "language"] += p["numel"]
    write(output / "parameters.json", dict(parameters=parameters, shared_aliases=aliases))
    # Metadata count must explain the fixed checkpoint index at two bytes per element.
    require(count * 2 == index["metadata"]["total_size"], "architecture count does not match index BF16-size hypothesis")
    text = config.text_config
    layers, heads, kv_heads = text.num_hidden_layers, text.num_attention_heads, text.num_key_value_heads
    head_dim = text.hidden_size // heads
    processor = read(LAB / "results/processor-v1/report.json")
    longest = max(r["input_tokens"] for r in processor["records"])
    cases = []
    for seq in (longest + 512, 8192):
        for dtype, element in (("float32",4),("bfloat16",2)):
            cases.append(dict(sequence_positions=seq, dtype=dtype, batch=1, beams=1,
                              parameter_storage_bytes=count*element,
                              kv_cache_element_bytes=2*layers*kv_heads*head_dim*seq*element,
                              one_language_attention_score_bytes=heads*seq*seq*element,
                              one_language_float32_softmax_array_bytes=heads*seq*seq*4,
                              meaning="arithmetic tensor sizes, not simultaneously resident peak or measured RAM/VRAM"))
    plan = read(LAB / "research-plan-v4/plan.json")
    job_counts = []
    for profile in plan["protocol"]["profiles"]:
        for rank in range(profile["world_size"]):
            jobs = [j for j in plan["jobs"] if j["profile"] == profile["id"] and j["rank"] == rank]
            n = len(jobs)
            job_counts.append(dict(profile=profile["id"],rank=rank,jobs=n,
                                   max_reserved_attempts=2*n,max_model_deadline_seconds=2*n*300,
                                   meaning="policy ceiling for model attempt deadlines only; initialization/archive/cleanup not bounded by this product"))
    report = dict(schema="lab123-resource-design-v1", parameter_count=count, parameter_groups=dict(groups),
                  shared_aliases=aliases, unique_parameter_tensors=len(parameters),
                  checkpoint_tensor_bytes=index["metadata"]["total_size"],
                  checkpoint_file_bytes=sum(w["bytes"] for w in LOCK["weights"]),
                  configuration=dict(layers=layers, query_heads=heads, kv_heads=kv_heads, head_dim=head_dim,
                                     max_observed_input_tokens=longest, output_budget=512), cases=cases, rank_budget=job_counts,
                  meta_construction_seconds=time.perf_counter()-started, actual_model_forward_calls=0,
                  loaded_pretrained_weights=False, parameter_values_allocated=False,
                  actual_device_inference=False, CUDA_operations=0, no_model_download=True,
                  dtype_scope="constructor metadata dtype not used as an inference measurement; explicit 4/2 byte arithmetic",
                  sources=[identity(model_dir/"config.json"),identity(model_dir/"model.safetensors.index.json"),
                           identity(Path(transformers.__file__).parent/"models/qwen2_vl/modeling_qwen2_vl.py"),
                           identity(LAB/"results/processor-v1/report.json"),identity(LAB/"research-plan-v4/plan.json")],
                  packages={name:importlib.metadata.version(name) for name in ("torch","transformers")})
    write(output/"report.json", report)
    write(output/"manifest.json", {"files":[identity(p,output) for p in sorted(output.rglob("*")) if p.is_file()]})
    print(canonical({k:report[k] for k in ("parameter_count","parameter_groups","checkpoint_file_bytes","cases","actual_model_forward_calls")}).decode())


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--output", required=True)
    args=parser.parse_args()
    derive(args.model_dir,args.output)
