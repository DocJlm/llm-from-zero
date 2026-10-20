"""Recompute parameter/cache arithmetic without constructing or importing a model."""
import argparse
from collections import defaultdict
import math
from pathlib import Path
from common_v1 import LAB, ROOT, canonical, identity, new_output, read, require, verify_manifest, write


def audit(run, output):
    run = Path(run).resolve()
    verify_manifest(run)
    report = read(run / "report.json")
    config = read(ROOT / report["sources"][0]["path"])
    h, i, v, n = [config[k] for k in ("hidden_size","intermediate_size","vocab_size","num_hidden_layers")]
    kv = config["num_key_value_heads"] * (h // config["num_attention_heads"])
    language_per_layer = 2*h*h + 2*h*kv + h + 2*kv + 3*h*i + 2*h
    language = v*h + n*language_per_layer + h
    c = config["vision_config"]
    d, m = c["embed_dim"], int(c["embed_dim"]*c["mlp_ratio"])
    patch = d*c["in_chans"]*c["temporal_patch_size"]*c["patch_size"]**2
    vision_per_layer = 4*d*d + 4*d + 2*d*m + m+d + 4*d
    merged = d*c["spatial_merge_size"]**2
    merger = 2*d + merged*merged+merged + merged*h+h
    vision = patch+c["depth"]*vision_per_layer+merger
    require({"language":language,"vision":vision} == report["parameter_groups"], "closed-form count differs")
    params = read(run/"parameters.json")
    require(sum(math.prod(p["shape"]) for p in params["parameters"]) == language+vision == report["parameter_count"], "shape count")
    require(len(params["shared_aliases"]) == 1 and params["shared_aliases"][0]["name"] == "lm_head.weight", "shared head")
    for case in report["cases"]:
        size=4 if case["dtype"] == "float32" else 2
        s=case["sequence_positions"]
        require(case["parameter_storage_bytes"] == (language+vision)*size, "parameter bytes")
        require(case["kv_cache_element_bytes"] == sum(2*kv*s*size for _ in range(n)), "KV bytes")
        require(case["one_language_attention_score_bytes"] == config["num_attention_heads"]*s*s*size, "attention bytes")
    lock=read(ROOT/"labs/114-multimodal-evidence/qwen-model-lock-v1.json")
    implementation=next(e for e in report["sources"] if e["path"].endswith("modeling_qwen2_vl.py"))
    require(implementation["sha256"] == next(e["sha256"] for e in lock["source_files"] if e["name"].endswith("modeling_qwen2_vl.py")), "fixed implementation")
    # Weight-balanced two-device proposal; not an executable sharded generation backend.
    device_map={"model.visual":0, "model.language_model.embed_tokens":0,
                "model.language_model.norm":1, "model.language_model.rotary_emb":0, "lm_head":0}
    device_map.update({f"model.language_model.layers.{k}":0 if k<4 else 1 for k in range(n)})
    def owner(name):
        matches=[(len(prefix),device) for prefix,device in device_map.items() if name == prefix or name.startswith(prefix+".")]
        require(matches,"unmapped parameter "+name)
        return max(matches)[1]
    totals=defaultdict(int)
    for p in params["parameters"]:
        totals[owner(p["name"])]+=p["numel"]
    require(all(owner(a["name"]) == owner(a["same_as"]) for a in params["shared_aliases"]), "split tied parameters")
    output=new_output(output)
    (output/"audit_resource_design_v1.py").write_bytes(Path(__file__).read_bytes())
    mapping=dict(schema="lab123-proposed-shard-map-v1", state="design_not_executed", device_map=device_map,
                 unique_parameters_by_device=dict(totals), parameter_coverage_verified=True, tied_parameter_colocation_verified=True,
                 buffer_placement_runtime_verified=False, actual_sharded_model_forward_calls=0,
                 requires="new fixed backend with dispatch hooks, data/buffer device checks, source lock, owned process and result tests; ordinary rank runner cannot accept this map",
                 notes="vision+embedding+first4 language layers on device0, remaining24 and final norm on device1; tied output head returns to device0")
    write(output/"proposed-shard-map.json",mapping)
    result=dict(passed=True, formula_language=language,formula_vision=vision,language_parameters_per_layer=language_per_layer,
                vision_parameters_per_block=vision_per_layer,vision_patch_parameters=patch,vision_merger_parameters=merger,
                two_device_parameter_counts=dict(totals), config_source=report["sources"][0],
                meta_run_manifest=identity(run/"manifest.json"), actual_model_forward_calls=0,
                arithmetic_is_not_peak_measurement=True)
    write(output/"report.json",result)
    write(output/"manifest.json",{"files":[identity(p,output) for p in sorted(output.rglob("*")) if p.is_file()]})
    print(canonical(result).decode())


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run",required=True);p.add_argument("--output",required=True)
    a=p.parse_args();audit(a.run,a.output)
